<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { post } from "../../api/client";
import { refreshAuth, state } from "../../api/state";
const router = useRouter(),
  route = useRoute();
const username = ref(""),
  password = ref(""),
  bootstrap = ref(""),
  loading = ref(true),
  busy = ref(false),
  error = ref("");
async function load() {
  loading.value = true;
  error.value = "";
  try {
    await refreshAuth();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
async function submit() {
  busy.value = true;
  error.value = "";
  try {
    await post(`/auth/${state.auth.configured ? "login" : "setup"}`, {
      username: username.value,
      password: password.value,
      bootstrap_token: bootstrap.value,
    });
    password.value = "";
    bootstrap.value = "";
    await refreshAuth();
    const redirect = String(route.query.redirect || "/");
    await router.push(
      redirect.startsWith("/") &&
        !redirect.startsWith("//") &&
        !redirect.startsWith("/login")
        ? redirect
        : "/",
    );
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="auth-page">
    <section class="auth-story">
      <span class="eyebrow">CREWAI BASE / 01</span>
      <h1>让想法，<br />成为应用。</h1>
      <p>
        一个清晰、可扩展的起点。<br />连接模型，组织工作流，交付你的下一个 AI
        产品。
      </p>
      <div class="auth-stack">
        FastAPI <span>+</span> Vue 3 <span>+</span> CrewAI
      </div>
    </section>
    <section class="auth-form">
      <div class="auth-card">
        <span class="eyebrow">WORKSPACE ACCESS</span>
        <h2>{{ state.auth.configured ? "登录工作空间" : "创建管理员" }}</h2>
        <p class="muted">
          {{
            state.auth.configured
              ? "欢迎回来，继续你的构建。"
              : "使用服务器环境文件中的初始化凭证完成首次设置。"
          }}
        </p>
        <p v-if="loading" role="status">正在连接服务器…</p>
        <form v-else @submit.prevent="submit">
          <label for="username">账号</label
          ><el-input
            id="username"
            v-model="username"
            autocomplete="username"
            maxlength="80"
            required
          /><label for="password">密码</label
          ><el-input
            id="password"
            v-model="password"
            type="password"
            show-password
            :autocomplete="
              state.auth.configured ? 'current-password' : 'new-password'
            "
            minlength="10"
            maxlength="128"
            required
          /><template v-if="!state.auth.configured"
            ><label for="bootstrap">初始化凭证</label
            ><el-input
              id="bootstrap"
              v-model="bootstrap"
              type="password"
              autocomplete="off"
              required
          /></template>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <el-button
            type="primary"
            native-type="submit"
            :loading="busy"
            class="full-width"
            >{{ state.auth.configured ? "登录" : "创建并进入" }} →</el-button
          ><el-button v-if="error" text @click="load">重新连接</el-button>
        </form>
        <small class="auth-note">单管理员 · 自托管 · 数据持久化</small>
      </div>
    </section>
  </div>
</template>
