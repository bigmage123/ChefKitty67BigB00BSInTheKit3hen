<script setup>
import { ref } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import SideMenu from './components/SideMenu.vue'
import AppNotice from './components/AppNotice.vue'

const route = useRoute()
const menuOpen = ref(false)
</script>

<template>
  <AppHeader :menu-open="menuOpen" :hide-menu="!!route.meta.hideMenu" @open-menu="menuOpen = true" />
  <SideMenu v-if="!route.meta.hideMenu" :open="menuOpen" @close="menuOpen = false" />
  <RouterView />
  <AppNotice />
</template>