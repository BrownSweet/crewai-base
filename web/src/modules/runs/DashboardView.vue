<script setup lang="ts">
import { onMounted, ref } from "vue";
import { request } from "../../api/client";
import { state } from "../../api/state";
import type { Run, UsageReport, Worker, Workflow } from "../../api/types";
import { dateTime, statusLabel } from "../../api/format";
import PageState from "../../components/PageState.vue";
const loading = ref(true),
  error = ref(""),
  runs = ref<Run[]>([]),
  worker = ref<Worker | null>(null),
  usage = ref<UsageReport | null>(null),
  workflows = ref<Workflow[]>([]);
async function load() {
  loading.value = true;
  error.value = "";
  try {
    [runs.value, worker.value, usage.value, workflows.value] =
      await Promise.all([
        request<Run[]>("/runs"),
        request<Worker>("/system/worker"),
        request<UsageReport>("/usage"),
        request<Workflow[]>("/workflows"),
      ]);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">OVERVIEW</span>
      <h1>工作台</h1>
      <p>欢迎使用 {{ state.config.project_name }}，从这里开始构建。</p>
    </div>
    <router-link to="/runs/new" class="primary-link">＋ 创建运行</router-link>
  </div>
  <PageState :loading="loading" :error="error" @retry="load"
    ><section class="hero-panel">
      <div>
        <span class="eyebrow">YOUR NEXT IDEA STARTS HERE</span>
        <h2>连接能力，<br />让工作流开始运转。</h2>
        <p>
          基础设施已就位。用一个文档整理任务，<br />走通从输入到结构化结果的完整路径。
        </p>
        <router-link to="/runs/new">开始第一个任务 <span>↗</span></router-link>
      </div>
      <div class="flow-visual" aria-label="输入资料、AI 工作流、结构化结果">
        <div class="flow-node">
          ▱ <span>输入资料<small>文字 / 文档</small></span>
        </div>
        <div class="flow-line" />
        <div class="flow-node highlighted">
          ✳ <span>CrewAI Flow<small>整理 / 校验</small></span
          ><span class="flow-dot" />
        </div>
        <div class="flow-line" />
        <div class="flow-node">
          ▤ <span>结构化结果<small>摘要 / 要点 / JSON</small></span>
        </div>
      </div>
    </section>
    <div class="stats-grid">
      <div class="stat-card">
        <span>已注册工作流</span
        ><strong>{{ workflows.length.toString().padStart(2, "0") }}</strong
        ><small>代码注册，按需扩展</small>
      </div>
      <div class="stat-card">
        <span>最近运行</span
        ><strong>{{ runs.length.toString().padStart(2, "0") }}</strong
        ><small>最近 50 条中的记录</small>
      </div>
      <div class="stat-card">
        <span>累计模型调用</span><strong>{{ usage?.total_calls || 0 }}</strong
        ><small>包含连接测试与任务调用</small>
      </div>
      <div class="stat-card">
        <span>Worker 状态</span
        ><strong class="worker-value" :class="{ error: !worker?.alive }"
          ><i :class="{ alive: worker?.alive }" />{{
            worker?.alive ? "在线" : "离线"
          }}</strong
        ><small>{{
          worker?.alive ? "准备接收后台任务" : "请启动独立 Worker 进程"
        }}</small>
      </div>
    </div>
    <section class="panel">
      <div class="section-heading">
        <div>
          <span class="eyebrow">ACTIVITY</span>
          <h2>最近运行</h2>
        </div>
        <router-link to="/runs">查看全部 →</router-link>
      </div>
      <PageState
        :empty="!runs.length"
        empty-text="还没有运行记录。创建一个任务，让工作流开始运转。"
        ><div class="run-row" v-for="run in runs.slice(0, 5)" :key="run.id">
          <div class="run-symbol">▤</div>
          <router-link :to="`/runs/${run.id}`" class="run-title"
            >{{ run.title
            }}<small>{{ dateTime(run.created_at) }}</small></router-link
          ><span class="status" :class="run.status">{{
            statusLabel[run.status]
          }}</span
          ><router-link :to="`/runs/${run.id}`" aria-label="查看运行详情"
            >↗</router-link
          >
        </div></PageState
      >
    </section>
    <div class="info-grid">
      <section class="panel">
        <span class="eyebrow">READY TO EXTEND</span>
        <h3>清晰的模块边界</h3>
        <p class="muted">
          基础能力与业务示例独立组织。新增模块时，按目录 README
          和功能指南完成接口、页面与验证。
        </p>
      </section>
      <section class="panel">
        <span class="eyebrow">BUILT FOR YOUR SERVER</span>
        <h3>从本机到服务器</h3>
        <p class="muted">
          单应用 Docker 镜像，连接外部 MySQL。前端、API 与 Worker
          一起部署，运行数据持久保存。
        </p>
      </section>
    </div></PageState
  >
</template>
