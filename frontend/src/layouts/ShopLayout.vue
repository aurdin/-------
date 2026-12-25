<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import AuthPanel from '../components/AuthPanel.vue'
import CartPanel from '../components/CartPanel.vue'
</script>

<template>
    <div class="shop-layout">
        <header class="shop-layout__header">
            <h1>SmEl</h1>
            <p>Smart Electric — frontend</p>

            <nav aria-label="Основная навигация">
                <RouterLink to="/">
                    Главная
                </RouterLink>

                |

                <RouterLink to="/catalog">
                    Каталог
                </RouterLink>
            </nav>
        </header>

        <hr>

        <div class="shop-layout__page">
            <RouterView />
        </div>

        <hr>

        <section class="shop-layout__panels" aria-label="Панели магазина">
            <AuthPanel />
            <CartPanel />
        </section>
    </div>
</template>
