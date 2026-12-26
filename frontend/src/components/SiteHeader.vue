<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import logoUrl from '../../pablic/SE.png'
import englishFlagUrl from '../../pablic/flags/en.svg'
import ukrainianFlagUrl from '../../pablic/flags/ua.svg'
import russianFlagUrl from '../../pablic/flags/ru.svg'
import { useAuthStore } from '../stores/auth'
import { useCartStore } from '../stores/cart'

const emit = defineEmits<{
    openAuth: []
    openCart: []
}>()

const router = useRouter()
const authStore = useAuthStore()
const cartStore = useCartStore()

const languages = [
    { code: 'EN', flag: englishFlagUrl, name: 'English' },
    { code: 'UK', flag: ukrainianFlagUrl, name: 'Українська' },
    { code: 'RU', flag: russianFlagUrl, name: 'Русский' },
] as const

const currentLanguageIndex = ref(0)
const currentLanguage = computed(() => languages[currentLanguageIndex.value]!)
const searchQuery = ref('')
const isMobileMenuOpen = ref(false)

const cycleLanguage = () => {
    currentLanguageIndex.value = (currentLanguageIndex.value + 1) % languages.length
}

const submitSearch = async () => {
    const query = searchQuery.value.trim()
    if (!query) return

    isMobileMenuOpen.value = false
    await router.push({ name: 'catalog', query: { search: query } })
}
</script>

<template>
    <header class="site-header">
        <div class="site-header__top">
            <RouterLink class="site-header__brand" to="/" aria-label="SmEl — на главную">
                <img class="site-header__logo" :src="logoUrl" alt="Логотип Smart Electric">
                <span class="site-header__brand-name">
                    <span class="site-header__smart">Smart</span>
                    <span class="site-header__electric">Electric</span>
                </span>
            </RouterLink>

            <form class="site-header__search" role="search" @submit.prevent="submitSearch">
                <label class="site-header__visually-hidden" for="site-search">Поиск товаров</label>
                <input id="site-search" v-model="searchQuery" type="search" placeholder="Поиск товаров" autocomplete="off">
                <button class="site-header__search-submit" type="submit" aria-label="Найти">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.4" /><path d="m16 16 4.2 4.2" /></svg>
                </button>
            </form>

            <div class="site-header__actions">
                <button class="site-header__action site-header__account" type="button" @click="emit('openAuth')">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="3.5" /><path d="M4.8 20c.7-3.2 3.4-5.1 7.2-5.1s6.5 1.9 7.2 5.1" /></svg>
                    <span>{{ authStore.isAuthenticated ? authStore.user?.username : 'Аккаунт' }}</span>
                </button>

                <span class="site-header__action site-header__favorite" role="img" aria-label="Избранное">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.4 5.8a5 5 0 0 0-7.1 0L12 7.1l-1.3-1.3a5 5 0 0 0-7.1 7.1L12 21l8.4-8.1a5 5 0 0 0 0-7.1Z" /></svg>
                    <span>Избранное</span>
                </span>

                <button class="site-header__action site-header__cart" type="button" @click="emit('openCart')">
                    <span class="site-header__icon-wrap">
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h2l2.2 11.1a2 2 0 0 0 2 1.6h7.9a2 2 0 0 0 2-1.6L21 8H6" /><circle cx="10" cy="20" r="1" /><circle cx="18" cy="20" r="1" /></svg>
                        <span v-if="cartStore.cart" class="site-header__cart-count">{{ cartStore.itemsCount }}</span>
                    </span>
                    <span>Корзина</span>
                </button>

                <button class="site-header__language" type="button" :aria-label="'Язык: ' + currentLanguage.name + '. Переключить язык'" @click="cycleLanguage">
                    <img :src="currentLanguage.flag" :alt="currentLanguage.name">
                    <span>{{ currentLanguage.code }}</span>
                </button>

                <button class="site-header__menu-toggle" type="button" :aria-expanded="isMobileMenuOpen" aria-controls="site-navigation" :aria-label="isMobileMenuOpen ? 'Закрыть меню' : 'Открыть меню'" @click="isMobileMenuOpen = !isMobileMenuOpen">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path v-if="!isMobileMenuOpen" d="M4 6h16M4 12h16M4 18h16" /><path v-else d="m6 6 12 12M18 6 6 18" /></svg>
                    <span>Меню</span>
                </button>
            </div>
        </div>

        <nav id="site-navigation" class="site-header__navigation" :class="{ 'site-header__navigation--open': isMobileMenuOpen }" aria-label="Основная навигация">
            <RouterLink to="/" @click="isMobileMenuOpen = false">Главная</RouterLink>
            <RouterLink to="/catalog" @click="isMobileMenuOpen = false">Каталог</RouterLink>
        </nav>
    </header>
</template>

<style scoped>
.site-header { --surface: #e9eef5; --ink: #25364b; --blue: #1769aa; color: var(--ink); padding: 1.2rem clamp(1rem, 3vw, 2.75rem) .9rem; background: var(--surface); border-radius: 0 0 1.5rem 1.5rem; box-shadow: 8px 8px 18px #c7cdd4, -8px -8px 18px #fff; }
.site-header__top { display: grid; grid-template-columns: auto minmax(14rem, 1fr) auto; align-items: center; gap: clamp(1.25rem, 3vw, 3rem); }
.site-header__brand { display: inline-flex; align-items: center; gap: .7rem; color: inherit; text-decoration: none; white-space: nowrap; }
.site-header__logo { display: block; width: clamp(3.2rem, 5vw, 4.5rem); height: clamp(3.2rem, 5vw, 4.5rem); object-fit: contain; }
.site-header__brand-name { display: grid; font-size: clamp(1rem, 1.5vw, 1.35rem); font-style: italic; font-weight: 750; line-height: 1.05; }
.site-header__smart { color: #1769aa; }
.site-header__electric { color: #dda900; }
.site-header__search { display: flex; min-width: 0; align-items: center; padding: .25rem .35rem .25rem 1rem; border-radius: 999px; background: var(--surface); box-shadow: inset 4px 4px 8px #c8cfd7, inset -4px -4px 8px #fff; }
.site-header__search input { width: 100%; min-width: 0; padding: .75rem .4rem; color: inherit; font: inherit; border: 0; outline: 0; background: transparent; }
.site-header__search input::placeholder { color: #78889a; }
.site-header__search-submit, .site-header__language, .site-header__menu-toggle { display: inline-flex; flex: 0 0 auto; align-items: center; justify-content: center; gap: .45rem; color: var(--ink); font: inherit; font-weight: 700; border: 0; cursor: pointer; background: var(--surface); box-shadow: 4px 4px 8px #c8cfd7, -4px -4px 8px #fff; }
.site-header__search-submit { width: 2.65rem; height: 2.65rem; color: white; border-radius: 50%; background: var(--blue); }
.site-header__actions { display: flex; align-items: center; justify-content: flex-end; gap: clamp(.65rem, 1.5vw, 1.5rem); }
.site-header__action { display: inline-grid; justify-items: center; gap: .3rem; max-width: 7.5rem; padding: .45rem .6rem; color: inherit; font: inherit; font-size: .78rem; text-align: center; text-decoration: none; border: 0; border-radius: .85rem; background: var(--surface); box-shadow: 4px 4px 8px #c8cfd7, -4px -4px 8px #fff; }
button.site-header__action { cursor: pointer; }
.site-header__action:hover, .site-header__language:hover, .site-header__menu-toggle:hover { color: var(--blue); }
.site-header__action svg, .site-header__search-submit svg, .site-header__menu-toggle svg { width: 1.45rem; height: 1.45rem; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.site-header__icon-wrap { position: relative; }
.site-header__cart-count { position: absolute; top: -.45rem; right: -.65rem; min-width: 1.2rem; padding: .08rem .25rem; color: white; font-size: .68rem; line-height: 1.2; border-radius: 999px; background: var(--blue); }
.site-header__language { min-height: 2.8rem; padding: .45rem .65rem; border-radius: .8rem; }
.site-header__language img { width: 1.45rem; height: 1rem; object-fit: cover; }
.site-header__navigation { display: none; gap: .75rem; margin-top: 1rem; padding-top: .85rem; border-top: 1px solid rgb(75 93 112 / 12%); }
.site-header__navigation a { padding: .55rem 1rem; color: inherit; font-weight: 650; text-decoration: none; border-radius: .75rem; }
.site-header__navigation a:hover, .site-header__navigation a.router-link-active { color: var(--blue); box-shadow: inset 3px 3px 6px #c8cfd7, inset -3px -3px 6px #fff; }
.site-header__menu-toggle { display: none; }
.site-header__visually-hidden { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
@media (max-width: 767px) {
    .site-header { padding: .8rem 1rem 1rem; border-radius: 0 0 1.15rem 1.15rem; }
    .site-header__top { grid-template-columns: 1fr auto; gap: .8rem 1rem; }
    .site-header__brand { grid-column: 1; grid-row: 1; }
    .site-header__logo { width: 3rem; height: 3rem; }
    .site-header__brand-name { font-size: 1rem; }
    .site-header__search { grid-column: 1 / -1; grid-row: 2; width: 100%; box-sizing: border-box; }
    .site-header__actions { grid-column: 2; grid-row: 1; gap: .55rem; }
    .site-header__account, .site-header__favorite, .site-header__cart { display: none; }
    .site-header__language { min-height: 2.5rem; padding: .35rem .5rem; }
    .site-header__menu-toggle { display: inline-flex; min-height: 2.5rem; padding: .35rem .6rem; border-radius: .8rem; }
    .site-header__navigation { display: none; flex-direction: column; gap: .3rem; margin-top: .9rem; padding: .75rem; border: 0; border-radius: 1rem; box-shadow: inset 4px 4px 8px #c8cfd7, inset -4px -4px 8px #fff; }
    .site-header__navigation--open { display: flex; }
}
@media (min-width: 768px) and (max-width: 1100px) {
    .site-header__top { grid-template-columns: auto minmax(12rem, 1fr) auto; gap: 1rem; }
    .site-header__action { padding-inline: .35rem; font-size: .7rem; }
}
</style>
