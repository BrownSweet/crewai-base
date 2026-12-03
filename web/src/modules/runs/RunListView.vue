<script setup lang="ts">
import { onMounted, ref } from "vue";
import { request } from "../../api/client";
import type { Run } from "../../api/types";
import { dateTime, statusLabel } from "../../api/format";
import PageState from "../../components/PageState.vue";
const runs = ref<Run[]>([]),
  loading = ref(true),
  error = ref(""),
  more = ref(false),
  busy = ref(false);
async function load(append = false) {
  if (append) busy.value = true;
  else loading.value = true;
  error.value = "";
  try {
    const rows = await request<Run[]>(
      `/runs?offset=${append ? runs.value.length : 0}`,
    );
    runs.value = append ? [...runs.value, ...rows] : rows;
    more.value = rows.length === 50;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
    busy.value = false;
  }
}
onMounted(() => load());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">RUN HISTORY</span>
      <h1>运行记录</h1>
      <p>追踪每一次执行，保留输入、模型快照与结果。</p>
    </div>
    <div class="actions">
      <el-button @click="load()">刷新</el-button
      ><router-link to="/runs/new" class="primary-link"
        >＋ 创建运行</router-link
      >
    </div>
  </div>
  <section class="panel">
    <PageState
      :loading="loading"
      :error="error"
      :empty="!runs.length"
      empty-text="暂无运行记录，点击「创建运行」开始。"
      @retry="load()"
      ><div v-for="run in runs" :key="run.id" class="run-row">
        <div class="run-symbol">▤</div>
        <router-link :to="`/runs/${run.id}`" class="run-title"
          >{{ run.title
          }}<small
            >{{ run.model_snapshot.name }} ·
            {{ dateTime(run.created_at) }}</small
          ></router-link
        ><span class="status" :class="run.status">{{
          statusLabel[run.status]
        }}</span
        ><router-link :to="`/runs/${run.id}`">查看 →</router-link>
      </div>
      <el-button v-if="more" :loading="busy" @click="load(true)"
        >加载更多</el-button
      ></PageState
    >
  </section>
</template>
