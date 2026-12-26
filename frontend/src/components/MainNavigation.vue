<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
    <nav class="main-navigation" aria-label="Разделы магазина">
        <RouterLink class="main-navigation__item" to="/">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z" /></svg>
            <span>Главная</span>
        </RouterLink>

        <RouterLink class="main-navigation__item main-navigation__item--catalog" to="/catalog">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h7v6H4zM13 5h7v6h-7zM4 13h7v6H4zM13 13h7v6h-7z" /></svg>
            <span>Каталог товаров</span>
        </RouterLink>

        <button class="main-navigation__item" type="button" disabled>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.2 5.1 5.5.5-4.2 3.6 1.3 5.4-4.8-2.9-4.8 2.9 1.3-5.4-4.2-3.6 5.5-.5z" /></svg>
            <span>Акции</span>
        </button>

        <button class="main-navigation__item" type="button" disabled>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16v13H4zM8 7V5a4 4 0 0 1 8 0v2M8 13h8" /></svg>
            <span>Скидки</span>
        </button>

        <button class="main-navigation__item" type="button" disabled>
            <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 10h18M7 15h4" /></svg>
            <span>Оплата</span>
        </button>

        <button class="main-navigation__item" type="button" disabled>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h12v11H3zM15 10h4l3 3v4h-7z" /><circle cx="7.5" cy="18" r="1.5" /><circle cx="18.5" cy="18" r="1.5" /></svg>
            <span>Доставка</span>
        </button>

        <button class="main-navigation__item" type="button" disabled>
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18" /></svg>
            <span>О компании</span>
        </button>
    </nav>
</template>

<style scoped>
.main-navigation {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: clamp(.65rem, 1.4vw, 1.2rem);
    padding: 1rem clamp(1rem, 3vw, 2.75rem);
}

.main-navigation__item {
    display: inline-flex;
    min-width: 0;
    height: 3.75rem;
    box-sizing: border-box;
    align-items: center;
    justify-content: center;
    gap: .55rem;
    padding: .65rem .8rem;
    color: #2b3b50;
    font: inherit;
    font-weight: 650;
    line-height: 1.2;
    text-align: center;
    text-decoration: none;
    border: 0;
    border-radius: .9rem;
    background: #e9eef5;
    box-shadow: 5px 5px 10px #c7cdd4, -5px -5px 10px #fff;
    transition: transform 140ms ease, box-shadow 140ms ease, color 140ms ease;
}

button.main-navigation__item { cursor: not-allowed; }

.main-navigation__item svg {
    width: 1.2rem;
    height: 1.2rem;
    flex: 0 0 auto;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.7;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.main-navigation__item--catalog {
    color: #fff;
    background: #1769aa;
    box-shadow: 5px 5px 10px #aab8c6, -5px -5px 10px #fff;
}

.main-navigation__item:hover {
    transform: translateY(-2px);
    box-shadow: 7px 8px 13px #c2c9d1, -6px -6px 12px #fff;
}

.main-navigation__item--catalog:hover {
    color: #fff;
    box-shadow: 7px 8px 13px #aab8c6, -6px -6px 12px #fff;
}

.main-navigation__item:active {
    transform: translateY(0);
    box-shadow: inset 4px 4px 8px rgb(20 51 78 / 30%), inset -4px -4px 8px rgb(255 255 255 / 22%);
}

.main-navigation__item:focus-visible {
    outline: 3px solid #f0b900;
    outline-offset: 3px;
}

@media (min-width: 768px) and (max-width: 1100px) {
    .main-navigation { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}

@media (max-width: 767px) {
    .main-navigation { display: none; }
}
</style>
