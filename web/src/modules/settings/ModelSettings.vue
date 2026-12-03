<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { post, put, request } from "../../api/client";
import type { ModelProfile, Workflow } from "../../api/types";
import PageState from "../../components/PageState.vue";
const profiles = ref<ModelProfile[]>([]),
  workflows = ref<Workflow[]>([]),
  bindings = ref<Record<string, string>>({}),
  loading = ref(true),
  error = ref(""),
  actionError = ref(""),
  message = ref(""),
  saving = ref(false),
  testing = ref(""),
  editing = ref("");
const defaults = () => ({
  name: "",
  base_url: "",
  model: "",
  api_key: "",
  timeout_seconds: 120,
  input_price: "" as string | number,
  output_price: "" as string | number,
});
const form = reactive(defaults());
async function load() {
  loading.value = true;
  error.value = "";
  try {
    [profiles.value, workflows.value, bindings.value] = await Promise.all([
      request<ModelProfile[]>("/models"),
      request<Workflow[]>("/workflows"),
      request<Record<string, string>>("/models/bindings/all"),
    ]);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
function edit(profile: ModelProfile) {
  editing.value = profile.id;
  Object.assign(form, profile, {
    api_key: "",
    input_price: profile.input_price ?? "",
    output_price: profile.output_price ?? "",
  });
  message.value = "";
  actionError.value = "";
}
function reset() {
  editing.value = "";
  Object.assign(form, defaults());
}
async function save() {
  saving.value = true;
  actionError.value = "";
  message.value = "";
  try {
    const payload = {
      name: form.name,
      base_url: form.base_url,
      model: form.model,
      api_key: form.api_key || null,
      timeout_seconds: Number(form.timeout_seconds),
      input_price: form.input_price === "" ? null : Number(form.input_price),
      output_price: form.output_price === "" ? null : Number(form.output_price),
    };
    if (editing.value) await put(`/models/${editing.value}`, payload);
    else await post("/models", payload);
    reset();
    await load();
    message.value = "模型已保存。请在下方绑定工作流用途，再创建运行。";
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    saving.value = false;
  }
}
async function test(profile: ModelProfile) {
  testing.value = profile.id;
  actionError.value = "";
  message.value = "";
  try {
    await post(`/models/${profile.id}/test`, {});
    message.value = `${profile.name} 连接测试通过（已产生一次模型调用）`;
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    testing.value = "";
  }
}
async function bind(purpose: string) {
  actionError.value = "";
  try {
    await put(`/models/bindings/${purpose}`, {
      profile_id: bindings.value[purpose],
    });
    message.value = "用途绑定已保存";
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}
onMounted(load);
</script>
<template>
  <PageState :loading="loading" :error="error" @retry="load"
    ><p v-if="actionError" class="notice error" role="alert">
      {{ actionError }}
    </p>
    <p v-if="message" class="notice" role="status">{{ message }}</p>
    <section class="panel">
      <div class="section-heading">
        <h2>模型配置</h2>
        <span class="muted">OpenAI 兼容接口</span>
      </div>
      <div v-for="profile in profiles" :key="profile.id" class="model-row">
        <div>
          <strong>{{ profile.name }}</strong
          ><small>{{ profile.model }} · {{ profile.base_url }}</small
          ><small
            >API Key 已加密保存 · 超时 {{ profile.timeout_seconds }} 秒</small
          >
        </div>
        <div class="actions">
          <el-button :loading="testing === profile.id" @click="test(profile)"
            >测试连接</el-button
          ><el-button @click="edit(profile)">编辑</el-button>
        </div>
      </div>
      <div v-if="!profiles.length" class="state-block">
        尚未配置模型，请在下方添加。
      </div>
    </section>
    <form class="panel editor-form" @submit.prevent="save">
      <h2>{{ editing ? "编辑模型" : "添加模型" }}</h2>
      <div class="form-grid">
        <div>
          <label for="model-name">配置名称</label
          ><el-input
            id="model-name"
            v-model="form.name"
            placeholder="例如：主力文本模型"
            maxlength="80"
            required
          />
        </div>
        <div>
          <label for="model-id">模型名称</label
          ><el-input
            id="model-id"
            v-model="form.model"
            placeholder="服务商提供的模型 ID"
            maxlength="120"
            required
          />
        </div>
      </div>
      <label for="base-url">API 根地址</label
      ><el-input
        id="base-url"
        v-model="form.base_url"
        placeholder="https://api.example.com/v1"
        required
      /><label for="api-key"
        >API Key {{ editing ? "（留空保留原密钥）" : "" }}</label
      ><el-input
        id="api-key"
        v-model="form.api_key"
        type="password"
        show-password
        autocomplete="new-password"
        :required="!editing"
      />
      <div class="form-grid three">
        <div>
          <label for="timeout">请求超时 / 秒</label
          ><input
            id="timeout"
            v-model.number="form.timeout_seconds"
            type="number"
            min="5"
            max="600"
            required
          />
        </div>
        <div>
          <label for="input-price">输入 USD / 百万 Token</label
          ><input
            id="input-price"
            v-model="form.input_price"
            type="number"
            min="0"
            step="any"
            placeholder="留空表示未知"
          />
        </div>
        <div>
          <label for="output-price">输出 USD / 百万 Token</label
          ><input
            id="output-price"
            v-model="form.output_price"
            type="number"
            min="0"
            step="any"
            placeholder="留空表示未知"
          />
        </div>
      </div>
      <div class="form-bottom">
        <span class="muted"
          >保存不会调用模型；「测试连接」会产生一次调用。</span
        >
        <div>
          <el-button v-if="editing" @click="reset">取消编辑</el-button
          ><el-button type="primary" native-type="submit" :loading="saving"
            >保存模型</el-button
          >
        </div>
      </div>
    </form>
    <section class="panel editor-form">
      <h2>工作流用途绑定</h2>
      <p class="muted">新运行使用当前绑定；已创建的运行保留原模型快照。</p>
      <div v-for="workflow in workflows" :key="workflow.id" class="binding-row">
        <label :for="`binding-${workflow.id}`">{{ workflow.name }}</label
        ><el-select
          :id="`binding-${workflow.id}`"
          v-model="bindings[workflow.purpose]"
          placeholder="选择模型"
          ><el-option
            v-for="profile in profiles"
            :key="profile.id"
            :label="profile.name"
            :value="profile.id" /></el-select
        ><el-button
          :disabled="!bindings[workflow.purpose]"
          @click="bind(workflow.purpose)"
          >保存绑定</el-button
        >
      </div>
    </section></PageState
  >
</template>
