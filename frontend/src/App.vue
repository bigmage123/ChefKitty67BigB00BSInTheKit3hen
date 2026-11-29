<script setup>
import { ref } from 'vue'
import { RouterView } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import SideMenu from './components/SideMenu.vue'

const menuOpen = ref(false)
</script>

<template>
  <AppHeader :menu-open="menuOpen" @open-menu="menuOpen = true" />
  <SideMenu :open="menuOpen" @close="menuOpen = false" />
  <RouterView />
</template>