const routes = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      { path: '', component: () => import('@/pages/chapter3/MyTask301.vue'), meta: { title: 'To use vue-router' } },
      { path: 'my-task301', component: () => import('@/pages/chapter3/MyTask301.vue') },
      { path: 'my-task304', component: () => import('@/pages/chapter3/MyTask304.vue') },
      {
        path: 'my-task303',
        component: () => import('@/pages/chapter3/MyTask303.vue'),
        children: [
          { path: '', redirect: { name: 'volume' } },
          {
            path: 'flight',
            name: 'flight',
            meta: { title: 'Flight' },
            component: () => import('@/pages/chapter3/MyFlight303.vue'),
          },
          {
            path: 'volume',
            name: 'volume',
            meta: { title: 'Volume' },
            component: () => import('@/pages/chapter3/MyVolume303.vue'),
          },
        ],
      },
      {
        path: 'my-task302',
        component: () => import('@/pages/chapter3/MyTask302.vue'),
        children: [
          { path: '', redirect: { name: 'news' }, name: 'task302Default' },
          {
            path: 'news',
            name: 'news',
            meta: { title: 'MyNews302' },
            component: () => import('@/pages/chapter3/MyNews302.vue'),
          },
          {
            path: 'about',
            name: 'about',
            meta: { title: 'AboutMe' },
            component: () => import('@/pages/chapter3/AboutMe302.vue'),
          },
          {
            path: 'me/:id/:name/:age/:login?',
            name: 'info',
            props: true,
            meta: { title: 'Profile' },
            component: () => import('@/pages/chapter3/MyProfile302.vue'),
          },
        ],
      },
      { path: 'my-task101', alias: '/task101', component: () => import('@/pages/chapter1/MyTask101.vue') },
      { path: 'task102', component: () => import('@/pages/chapter1/MyTask102.vue') },
      { path: 'task103', component: () => import('@/pages/chapter1/MyTask103.vue') },
      { path: 'task104', component: () => import('@/pages/chapter1/MyTask104.vue') },
      { path: 'task105', component: () => import('@/pages/chapter1/MyTask105.vue') },
      { path: 'task106', component: () => import('@/pages/chapter1/MyTask106.vue') },
      { path: 'task107', component: () => import('@/pages/chapter1/MyTask107.vue') },
      { path: 'task108', component: () => import('@/pages/chapter1/MyTask108.vue') },
      { path: 'big-task01', component: () => import('@/pages/bigTasks/BigTask01.vue') },
      { path: 'big-task02', component: () => import('@/pages/bigTasks/BigTask02.vue') },
      { path: 'my-task201', alias: '/task201', component: () => import('@/pages/chapter2/MyTask201.vue') },
      { path: 'task202', component: () => import('@/pages/chapter2/MyTask202.vue') },
      { path: 'task203', component: () => import('@/pages/chapter2/MyTask203.vue') },
      { path: 'task204', component: () => import('@/pages/chapter2/MyTask204.vue') },
      { path: 'task206', component: () => import('@/pages/chapter2/MyTask206.vue') },
      { path: 'task205', component: () => import('@/pages/chapter2/MyTask205.vue') },
      { path: 'task207', component: () => import('@/pages/chapter2/MyTask207.vue') },
      { path: 'task208', component: () => import('@/pages/chapter2/MyTask208.vue') },
      { path: 'my-task401', component: () => import('@/pages/chapter4/MyTask401.vue') },
      { path: 'my-task402', component: () => import('@/pages/chapter4/MyTask402.vue') },
      { path: 'my-task403', component: () => import('@/pages/chapter4/MyTask403.vue') },
      { path: 'my-task404', component: () => import('@/pages/chapter4/MyTask404.vue') },


    ],
  },

  { path: '/big-task03', component: () => import('@/pages/bigTasks/BigTask03.vue') },
  { path: '/login-page', component: () => import('@/pages/bigTasks/LoginPage03.vue') },

  // Always leave this as last one,
  // but you can also remove it
  {
    path: '/:catchAll(.*)*',
    component: () => import('@/pages/ErrorNotFound.vue'),
  }
]

export default routes
