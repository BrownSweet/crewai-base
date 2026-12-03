<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { apiUrl, post, request } from "../../api/client";
import type { Progress, Run } from "../../api/types";
import { dateTime, statusLabel, terminal } from "../../api/format";
import PageState from "../../components/PageState.vue";
import MarkdownContent from "../../components/MarkdownContent.vue";
const route = useRoute(),
  router = useRouter(),
  run = ref<Run | null>(null),
  loading = ref(true),
  error = ref(""),
  retryError = ref(""),
  events = ref<Progress[]>([]),
  streamState = ref("连接中"),
  busy = ref(false);
let source: EventSource | null = null;
const id = computed(() => String(route.params.id));
async function reload() {
  run.value = await request<Run>(`/runs/${id.value}`);
}
async function load() {
  source?.close();
  events.value = [];
  loading.value = true;
  error.value = "";
  try {
    await reload();
    source = new EventSource(apiUrl(`/runs/${id.value}/events`));
    source.onopen = () => {
      streamState.value = "实时同步";
      void reload().catch(() => {});
    };
    source.onerror = () => {
      streamState.value = "连接中断，正在重连";
    };
    source.addEventListener("progress", (event) => {
      const row = JSON.parse((event as MessageEvent).data) as Progress;
      if (!events.value.some((item) => item.id === row.id))
        events.value.push(row);
      void reload().catch(() => {});
    });
    source.addEventListener("done", () => {
      source?.close();
      streamState.value = "已同步";
      void reload().catch(() => {});
    });
    source.addEventListener("auth_expired", () => {
      source?.close();
      void router.push("/login");
    });
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
async function retry() {
  busy.value = true;
  retryError.value = "";
  try {
    const next = await post<Run>(`/runs/${id.value}/retry`, {});
    await router.push(`/runs/${next.id}`);
  } catch (e) {
    retryError.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
watch(id, load, { immediate: true });
onUnmounted(() => source?.close());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">EXECUTION DETAIL</span>
      <h1>{{ run?.title || "运行详情" }}</h1>
      <p>{{ run?.id }}</p>
    </div>
    <el-button v-if="run && terminal(run.status)" :loading="busy" @click="retry"
      >基于原快照重试</el-button
    >
  </div>
  <p v-if="retryError" class="error" role="alert">{{ retryError }}</p>
  <PageState :loading="loading" :error="error" @retry="load"
    ><template v-if="run"
      ><div class="detail-meta panel">
        <span class="status" :class="run.status">{{
          statusLabel[run.status]
        }}</span
        ><span
          >模型 <strong>{{ run.model_snapshot.model }}</strong></span
        ><span
          >工作流
          <strong
            >{{ run.workflow_id }} / {{ run.workflow_version }}</strong
          ></span
        ><span>创建于 {{ dateTime(run.created_at) }}</span>
      </div>
      <p v-if="run.error" class="notice error" role="alert">{{ run.error }}</p>
      <p v-if="run.retry_of" class="muted">
        重试来源：<router-link :to="`/runs/${run.retry_of}`">{{
          run.retry_of
        }}</router-link>
      </p>
      <div class="detail-grid">
        <section class="panel">
          <div class="section-heading">
            <h2>运行结果</h2>
            <span class="muted">{{ streamState }}</span>
          </div>
          <template v-if="run.markdown"
            ><MarkdownContent :content="run.markdown" />
            <details>
              <summary>查看结构化 JSON</summary>
              <pre>{{ JSON.stringify(run.result, null, 2) }}</pre>
            </details></template
          >
          <div v-else class="state-block">
            {{
              terminal(run.status)
                ? "本次运行没有产生有效结果。"
                : "工作流正在处理，结果将在完成后显示。"
            }}
          </div>
        </section>
        <aside class="panel">
          <span class="eyebrow">PROGRESS LOG</span>
          <h2>执行进度</h2>
          <ol class="timeline">
            <li v-for="event in events" :key="event.id">
              <strong>{{ event.message }}</strong
              ><small>{{ dateTime(event.created_at) }}</small>
            </li>
          </ol>
        </aside>
      </div>
      <section class="panel">
        <h2>输入快照</h2>
        <pre class="source-text">{{
          run.input_payload?.text || "仅文档输入"
        }}</pre>
        <div
          v-for="file in run.input_payload?.files"
          :key="file.id"
          class="muted"
        >
          ▱ {{ file.filename }}
        </div>
      </section></template
    ></PageState
  >
</template>
