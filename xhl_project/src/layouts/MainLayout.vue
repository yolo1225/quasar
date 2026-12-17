<script setup lang="js">
import { reactive, ref, watch } from 'vue'
import EssentialLink from '@/components/EssentialLink.vue'
import { useRoute } from 'vue-router'

defineOptions({ name: 'MainLayout' })

const chap1Links = [
  { title: 'MyTask101', caption: 'Ref variable', icon: 'code', link: '/my-task101' },
  { title: 'MyTask102', caption: 'Reactive variable', icon: 'code', link: '/task102' },
  { title: 'MyTask103', caption: 'Watch and computed', icon: 'code', link: '/task103' },
  { title: 'MyTask104', caption: 'Watch effect', icon: 'code', link: '/task104' },
  { title: 'MyTask105', caption: 'Search component', icon: 'code', link: '/task105' },
  { title: 'MyTask106', caption: 'Contacts component', icon: 'code', link: '/task106' },
  { title: 'MyTask107', caption: 'Item component', icon: 'code', link: '/task107' },
  { title: 'MyTask108', caption: 'List component', icon: 'code', link: '/task108' },
]
const chap2Links = [
  {
    title: 'MyTask201',
    caption: 'Row and Column for flex display',
    icon: 'code',
    link: '/my-task201',
  },
  { title: 'MyTask202', caption: 'Flex alignment', icon: 'code', link: '/task202' },
  { title: 'MyTask203', caption: 'Card component', icon: 'code', link: '/task203' },
  { title: 'MyTask204', caption: 'Radio and Checkbox', icon: 'code', link: '/task204' },
  { title: 'MyTask205', caption: 'List with Menu', icon: 'code', link: '/task205' },
  { title: 'MyTask206', caption: 'List with Dialog', icon: 'code', link: '/task206' },
  { title: 'MyTask207', caption: 'Table with Popup Edit', icon: 'code', link: '/task207' },
  { title: 'MyTask208', caption: 'Excel Import', icon: 'code', link: '/task208' },
]
const chap3Links = [
  { title: 'MyTask304', caption: 'Tabs and tab panels', icon: 'code', link: '/my-task304' },
  {
    title: 'MyTask303',
    caption: 'Programmatic navigation and lifecycle',
    icon: 'code',
    link: '/my-task303',
  },
  {
    title: 'MyTask302',
    caption: 'Nested routes and route parameters',
    icon: 'code',
    link: '/my-task302',
  },
  { title: 'MyTask301', caption: 'To use vue-router', icon: 'code', link: '/my-task301' },
]
const chap4Links = [
  { title: 'MyTask401', caption: 'Pinia Store and Persistence', icon: 'code', link: '/my-task401' },
  { title: 'MyTask402', caption: 'Axios Authentication', icon: 'code', link: '/my-task402' },
  { title: 'MyTask403', caption: 'Test the Web APIs', icon: 'code', link: '/my-task403' },
  { title: 'MyTask404', caption: 'Rich text article editor', icon: 'code', link: '/my-task404' },
]
const bigTaskLinks = [
  { title: 'BigTask03', caption: 'Tabbed layout and navigation', icon: 'code', link: '/big-task03' },
  {
    title: 'BigTask02',
    caption: 'Flex layout design and data modification',
    icon: 'code',
    link: '/big-task02',
  },
  {
    title: 'BigTask01',
    caption: 'Reactive UI and Component Encapsulation',
    icon: 'code',
    link: '/big-task01',
  },
]
const chapterLinks = { chap1Links, chap2Links, chap3Links, chap4Links, bigTaskLinks }
const isExpanded = reactive({})
for (let k in chapterLinks) {
  isExpanded[k] = true
}
function expandAll() {
  for (let k in isExpanded) {
    isExpanded[k] = true
  }
}
function shrinkAll() {
  for (let k in isExpanded) {
    isExpanded[k] = false
  }
}
const caption = ref('Tcf 移动应用开发')
const route = useRoute()
const leftDrawerOpen = ref(false)
function toggleLeftDrawer() {
  leftDrawerOpen.value = !leftDrawerOpen.value
}
function findPathCaption(path) {
  for (let k in chapterLinks) {
    let links = chapterLinks[k]
    let link = links.find((v) => v.link === path)
    if (link) {
      return link.caption
    }
  }
  return null
}
watch(
  () => route.path,
  () => {
    let title = route?.meta?.title
    if (title) {
      caption.value = title
    } else {
      caption.value = findPathCaption(route.path) ?? caption.value
    }
  },
  { immediate: true },
)
</script>

<template>
  <q-layout view="hHh Lpr lFf">
    <q-header reveal elevated :class="$q.dark.isActive ? 'bg-dark' : 'bg-primary'">
      <q-toolbar>
        <q-btn flat dense round icon="menu" aria-label="Menu" @click="toggleLeftDrawer" />
        <q-toolbar-title>{{ caption }}</q-toolbar-title>
        <div>v{{ $q.version }}</div>
      </q-toolbar>
    </q-header>
    <q-drawer v-model="leftDrawerOpen" show-if-above bordered>
      <q-list>
        <q-item-label header>
          <div class="row q-gutter-sm items-center">
            <div class="col"><span>Essential Links</span></div>
            <div class="col-auto col-shrink">
              <div class="row justify-end q-gutter-md">
                <q-btn color="gray" icon="unfold_more" flat dense @click="expandAll" />
                <q-btn color="gray" icon="unfold_less" flat dense @click="shrinkAll" />
              </div>
            </div>
          </div>
        </q-item-label>
        <q-expansion-item
          v-for="(v, k) in chapterLinks"
          :key="k"
          v-model="isExpanded[k]"
          expand-separator
          icon="list"
          :label="k"
        >
          <EssentialLink v-for="link in v" :key="link.title" v-bind="link" />
        </q-expansion-item>
      </q-list>
    </q-drawer>
    <q-page-container class="container">
      <router-view v-slot="{ Component }">
        <keep-alive include="MyTask405">
          <component :is="Component"></component>
        </keep-alive>
      </router-view>
    </q-page-container>
  </q-layout>
</template>
