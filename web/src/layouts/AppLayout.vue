<script setup lang="ts">
import { ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { appUrl, post } from "../api/client";
import { state } from "../api/state";
const route = useRoute(),
  router = useRouter();
const open = ref(false);
function savedTheme() {
  try {
    return localStorage.getItem("crewai-base.theme") === "dark"
      ? "dark"
      : "light";
  } catch {
    return "light";
  }
}
const theme = ref(savedTheme());
watch(
  theme,
  (value) => {
    document.documentElement.classList.toggle("dark", value === "dark");
    try {
      localStorage.setItem("crewai-base.theme", value);
    } catch {
      /* Theme still works without storage. */
    }
  },
  { immediate: true },
);
watch(
  () => route.path,
  () => {
    open.value = false;
  },
);
const links = [
  { path: "/", label: "工作台", icon: "◫" },
  { path: "/runs", label: "运行记录", icon: "▤" },
  { path: "/files", label: "文件管理", icon: "▱" },
  { path: "/usage", label: "模型用量", icon: "◷" },
  { path: "/settings", label: "设置", icon: "⚙" },
];
const logoutError = ref("");
async function logout() {
  try {
    await post("/auth/logout", {});
    await router.push("/login");
  } catch {
    logoutError.value = "退出失败，请重试";
  }
}
</script>
<template>
  <div class="app-shell" @keydown.esc="open = false">
    <button
      v-if="open"
      class="nav-backdrop"
      aria-label="关闭导航"
      @click="open = false"
    />
    <aside class="sidebar" :class="{ open }">
      <router-link to="/" class="brand"
        ><img
          :src="
            appUrl(
              state.config.has_icon
                ? `api/v1/system/icon?v=${state.iconVersion}`
                : 'brand.svg',
            )
          "
          alt=""
        /><span
          >{{ state.config.project_name
          }}<small>AI APPLICATION FOUNDATION</small></span
        ></router-link
      >
      <div class="nav-caption">工作空间</div>
      <nav aria-label="主导航">
        <router-link
          v-for="link in links"
          :key="link.path"
          :to="link.path"
          :class="{
            active:
              link.path === '/'
                ? route.path === '/'
                : route.path.startsWith(link.path),
          }"
          :aria-current="
            (
              link.path === '/'
                ? route.path === '/'
                : route.path.startsWith(link.path)
            )
              ? 'page'
              : undefined
          "
          ><span aria-hidden="true">{{ link.icon }}</span
          >{{ link.label }}</router-link
        >
      </nav>
      <div class="sidebar-foot">
        <span class="version-pill">FRAMEWORK v0.1</span>
        <p>从一个清晰的底座，<br />构建下一个 AI 应用。</p>
        <small>FastAPI · Vue · CrewAI</small>
      </div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <div class="topbar-left">
          <button
            class="mobile-toggle"
            aria-label="展开导航"
            :aria-expanded="open"
            @click="open = !open"
          >
            ☰</button
          ><span class="breadcrumb"
            >工作空间 <span>/</span>
            <strong>{{ route.meta.title }}</strong></span
          >
        </div>
        <div class="topbar-actions">
          <label class="sr-only" for="theme">主题</label
          ><select id="theme" v-model="theme" class="theme-select">
            <option value="light">浅色</option>
            <option value="dark">深色</option></select
          ><span class="user-label">{{ state.auth.username || "管理员" }}</span
          ><button class="text-button" @click="logout">退出</button>
        </div>
      </header>
      <main>
        <p v-if="logoutError" class="error" role="alert">{{ logoutError }}</p>
        <slot />
      </main>
      <footer class="workspace-footer">
        CrewAI Base <span>可复用的 AI Web 应用底座</span>
      </footer>
    </div>
  </div>
</template>
