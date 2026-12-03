<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { post, request } from "../../api/client";
import type { FileItem, Run, Workflow } from "../../api/types";
import PageState from "../../components/PageState.vue";
const router = useRouter(),
  workflows = ref<Workflow[]>([]),
  files = ref<FileItem[]>([]);
const workflow = ref("document_summary"),
  title = ref("文档整理"),
  text = ref(""),
  selected = ref<string[]>([]),
  loading = ref(true),
  busy = ref(false),
  error = ref(""),
  submitError = ref(""),
  moreFiles = ref(false);
async function load() {
  loading.value = true;
  error.value = "";
  try {
    [workflows.value, files.value] = await Promise.all([
      request<Workflow[]>("/workflows"),
      request<FileItem[]>("/files"),
    ]);
    moreFiles.value = files.value.length === 50;
    if (workflows.value.length) workflow.value = workflows.value[0]!.id;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
async function loadFiles() {
  try {
    const rows = await request<FileItem[]>(
      `/files?offset=${files.value.length}`,
    );
    files.value.push(...rows);
    moreFiles.value = rows.length === 50;
  } catch (e) {
    submitError.value = (e as Error).message;
  }
}
async function submit() {
  busy.value = true;
  submitError.value = "";
  try {
    const run = await post<Run>("/runs", {
      workflow_id: workflow.value,
      title: title.value,
      text: text.value,
      file_ids: selected.value,
    });
    await router.push(`/runs/${run.id}`);
  } catch (e) {
    submitError.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">NEW EXECUTION</span>
      <h1>创建运行</h1>
      <p>准备资料，选择工作流，其余交给后台完成。</p>
    </div>
  </div>
  <PageState :loading="loading" :error="error" @retry="load"
    ><div class="editor-grid">
      <form class="panel editor-form" @submit.prevent="submit">
        <label for="workflow">工作流</label
        ><el-select id="workflow" v-model="workflow"
          ><el-option
            v-for="item in workflows"
            :key="item.id"
            :value="item.id"
            :label="item.name" /></el-select
        ><label for="run-title">运行名称</label
        ><el-input
          id="run-title"
          v-model="title"
          maxlength="120"
          required
        /><label for="source">输入文字</label
        ><el-input
          id="source"
          v-model="text"
          type="textarea"
          :rows="12"
          maxlength="60000"
          show-word-limit
          placeholder="粘贴需要整理的资料，或在下方选择已上传的文档…"
        /><label for="documents">附加文档</label
        ><el-select
          id="documents"
          v-model="selected"
          multiple
          filterable
          placeholder="可选，最多 5 个文档"
          ><el-option
            v-for="file in files.filter((item) => item.kind !== 'image')"
            :key="file.id"
            :label="file.filename"
            :value="file.id"
        /></el-select>
        <div class="form-helper">
          <router-link to="/files">上传新文档 ↗</router-link
          ><el-button v-if="moreFiles" text @click="loadFiles"
            >加载更多文件</el-button
          >
        </div>
        <p v-if="submitError" class="error" role="alert">{{ submitError }}</p>
        <div class="form-bottom">
          <span class="muted">提交后关闭页面，任务仍会继续执行。</span
          ><el-button
            type="primary"
            native-type="submit"
            :loading="busy"
            :disabled="!text.trim() && !selected.length"
            >开始运行 →</el-button
          >
        </div>
      </form>
      <aside class="panel guidance">
        <span class="eyebrow">WORKFLOW NOTES</span>
        <h3>文本与文档整理</h3>
        <ol>
          <li>
            <strong>准备输入</strong>
            <p>支持文字、PDF、DOCX、Markdown 和文本表格。</p>
          </li>
          <li>
            <strong>AI 整理</strong>
            <p>使用设置中绑定的模型，忠实整理提供的资料。</p>
          </li>
          <li>
            <strong>校验与归档</strong>
            <p>保存摘要、要点与结构化 JSON，可在历史记录中查阅。</p>
          </li>
        </ol>
        <p class="notice">
          合并输入默认最多 60,000 字符。图片和扫描件需要另外接入 OCR。
        </p>
        <router-link to="/settings">配置模型 →</router-link>
      </aside>
    </div></PageState
  >
</template>
