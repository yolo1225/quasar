<template>
  <router-view v-slot="{ Component }">
    <keep-alive include="MainLayout">
      <component :is="Component"></component>
    </keep-alive>
  </router-view>
</template>

<script setup lang="js"></script>
