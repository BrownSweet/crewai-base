<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiUrl, request } from "../../api/client";
import type { FileItem } from "../../api/types";
import { dateTime } from "../../api/format";
import PageState from "../../components/PageState.vue";
const files = ref<FileItem[]>([]),
  loading = ref(true),
  error = ref(""),
  uploadError = ref(""),
  busy = ref(false),
  more = ref(false),
  preview = ref<FileItem | null>(null);
async function load(append = false) {
  if (!append) loading.value = true;
  error.value = "";
  try {
    const rows = await request<FileItem[]>(
      `/files?offset=${append ? files.value.length : 0}`,
    );
    files.value = append ? [...files.value, ...rows] : rows;
    more.value = rows.length === 50;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
async function upload(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  busy.value = true;
  uploadError.value = "";
  const body = new FormData();
  body.append("file", file);
  try {
    await request("/files", { method: "POST", body });
    await load();
  } catch (e) {
    uploadError.value = (e as Error).message;
  } finally {
    busy.value = false;
    input.value = "";
  }
}
onMounted(() => load());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">SOURCE LIBRARY</span>
      <h1>文件管理</h1>
      <p>上传资料，在不同运行中重复使用。</p>
    </div>
    <label class="primary-link file-button"
      >{{ busy ? "正在解析…" : "＋ 上传文件"
      }}<input
        type="file"
        :disabled="busy"
        accept=".txt,.md,.csv,.tsv,.html,.htm,.pdf,.docx,.png,.jpg,.jpeg,.webp"
        @change="upload"
    /></label>
  </div>
  <p v-if="uploadError" class="notice error" role="alert">{{ uploadError }}</p>
  <p class="muted">
    默认单文件最大 20 MB。图片仅保存和预览；PDF、DOCX
    和文本将提取文字供工作流使用。
  </p>
  <section class="panel">
    <PageState
      :loading="loading"
      :error="error"
      :empty="!files.length"
      empty-text="文件库还是空的，上传第一份资料吧。"
      @retry="load()"
      ><div v-for="file in files" :key="file.id" class="run-row">
        <div class="run-symbol">{{ file.kind === "image" ? "▧" : "▱" }}</div>
        <div class="run-title">
          {{ file.filename
          }}<small
            >{{ (file.size_bytes / 1024).toFixed(1) }} KB ·
            {{ dateTime(file.created_at) }}</small
          >
        </div>
        <span class="file-kind">{{ file.kind }}</span
        ><el-button v-if="file.kind === 'image'" text @click="preview = file"
          >预览</el-button
        ><a :href="apiUrl(`/files/${file.id}/download`)">下载 ↓</a>
      </div>
      <el-button v-if="more" @click="load(true)">加载更多</el-button></PageState
    >
  </section>
  <el-dialog
    :model-value="!!preview"
    title="图片预览"
    width="min(760px, 92vw)"
    @close="preview = null"
    ><img
      v-if="preview"
      :src="apiUrl(`/files/${preview.id}/download?inline=true`)"
      :alt="preview.filename"
      class="image-preview"
  /></el-dialog>
</template>
