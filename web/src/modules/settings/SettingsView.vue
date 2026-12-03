<script setup lang="ts">
import { ref } from "vue";
import ModelSettings from "./ModelSettings.vue";
import SystemSettings from "./SystemSettings.vue";
import PasswordSettings from "./PasswordSettings.vue";
const tab = ref("models");
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">WORKSPACE SETTINGS</span>
      <h1>设置</h1>
      <p>管理模型、项目外观与管理员账户。</p>
    </div>
  </div>
  <el-tabs v-model="tab"
    ><el-tab-pane label="模型与用途" name="models"
      ><ModelSettings /></el-tab-pane
    ><el-tab-pane label="系统外观" name="system" lazy
      ><SystemSettings /></el-tab-pane
    ><el-tab-pane label="账户安全" name="password" lazy
      ><PasswordSettings /></el-tab-pane
  ></el-tabs>
</template>
