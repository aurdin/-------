import { createRouter, createWebHistory } from 'vue-router'
import ShopLayout from '../layouts/ShopLayout.vue'
import CatalogPage from '../views/CatalogPage.vue'
import HomePage from '../views/HomePage.vue'
import ProductPage from '../views/ProductPage.vue'

const router = createRouter({
    history: createWebHistory(),

    routes: [
        {
            path: '/',
            component: ShopLayout,
            children: [
                {
                    path: '',
                    name: 'home',
                    component: HomePage,
                },
                {
                    path: 'catalog',
                    name: 'catalog',
                    component: CatalogPage,
                },
                {
                    path: 'catalog/products/:business_code',
                    name: 'product',
                    component: ProductPage,
                },
            ],
        },
    ],
})

export default router
