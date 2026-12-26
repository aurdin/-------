<script setup lang="ts">
import { RouterView } from 'vue-router'
import MainNavigation from '../components/MainNavigation.vue'
import SiteHeader from '../components/SiteHeader.vue'
import AuthPanel from '../components/AuthPanel.vue'
import CartPanel from '../components/CartPanel.vue'

const focusPanel = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
    <div class="shop-layout">
        <SiteHeader @open-auth="focusPanel('auth-panel')" @open-cart="focusPanel('cart-panel')" />
        <MainNavigation />

        <div class="shop-layout__page">
            <RouterView />
        </div>

        <hr>

        <section class="shop-layout__panels" aria-label="Панели магазина">
            <div id="auth-panel" class="shop-layout__panel-target" tabindex="-1">
                <AuthPanel />
            </div>
            <div id="cart-panel" class="shop-layout__panel-target" tabindex="-1">
                <CartPanel />
            </div>
        </section>

        <footer class="shop-layout__footer" aria-label="Подвал магазина">
            <!-- Место для будущего компонента Footer. -->
        </footer>
    </div>
</template>
