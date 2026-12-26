<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import banner1 from '../../pablic/banners/P1010237.JPG'
import banner2 from '../../pablic/banners/P1010239.JPG'
import banner3 from '../../pablic/banners/P1010240.JPG'
import banner4 from '../../pablic/banners/P1010256.JPG'

const images = [banner1, banner2, banner3, banner4]
const activeIndex = ref(0)
const autoplayEnabled = ref(true)
let autoplayId: ReturnType<typeof setInterval> | undefined
let pointerStartX: number | undefined

function stopAutoplay() {
    autoplayEnabled.value = false
    if (autoplayId) {
        clearInterval(autoplayId)
        autoplayId = undefined
    }
}

function showSlide(index: number) {
    activeIndex.value = (index + images.length) % images.length
}

function selectSlide(index: number) {
    stopAutoplay()
    showSlide(index)
}

function showPrevious() {
    selectSlide(activeIndex.value - 1)
}

function showNext() {
    selectSlide(activeIndex.value + 1)
}

function onPointerDown(event: PointerEvent) {
    if (!event.isPrimary) return
    pointerStartX = event.clientX
}

function onPointerUp(event: PointerEvent) {
    if (pointerStartX === undefined) return
    const distance = event.clientX - pointerStartX
    pointerStartX = undefined

    if (Math.abs(distance) < 48) return

    stopAutoplay()
    showSlide(activeIndex.value + (distance < 0 ? 1 : -1))
}

function onPointerCancel() {
    pointerStartX = undefined
}

onMounted(() => {
    autoplayId = setInterval(() => showSlide(activeIndex.value + 1), 7000)
})

onUnmounted(() => {
    if (autoplayId) clearInterval(autoplayId)
})
</script>

<template>
    <section
        class="promo-banner"
        aria-label="Фотографии Smart Electric"
        aria-roledescription="карусель"
        @pointerdown="onPointerDown"
        @pointerup="onPointerUp"
        @pointercancel="onPointerCancel"
    >
        <div class="promo-banner__viewport">
            <Transition name="promo-banner-fade" mode="out-in">
                <img
                    :key="activeIndex"
                    class="promo-banner__image"
                    :src="images[activeIndex]"
                    alt=""
                    draggable="false"
                    fetchpriority="high"
                />
            </Transition>
        </div>

        <button
            class="promo-banner__arrow promo-banner__arrow--previous"
            type="button"
            aria-label="Предыдущее фото"
            @click="showPrevious"
        >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
        </button>
        <button
            class="promo-banner__arrow promo-banner__arrow--next"
            type="button"
            aria-label="Следующее фото"
            @click="showNext"
        >
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
        </button>

        <div class="promo-banner__indicators" aria-label="Выбор фото">
            <button
                v-for="(_, index) in images"
                :key="index"
                class="promo-banner__indicator"
                :class="{ 'promo-banner__indicator--active': index === activeIndex }"
                type="button"
                :aria-label="`Показать фото ${index + 1}`"
                :aria-current="index === activeIndex ? 'true' : undefined"
                @click="selectSlide(index)"
            />
        </div>
    </section>
</template>

<style scoped>
.promo-banner {
    --banner-surface: #e9eef5;
    --banner-blue: #1769aa;
    --banner-yellow: #f0b900;

    position: relative;
    width: 100%;
    height: clamp(18rem, 34vw, 31rem);
    overflow: hidden;
    border-radius: 1.35rem;
    background: var(--banner-surface);
    box-shadow: 8px 8px 18px #c7cdd4, -8px -8px 18px #fff;
    touch-action: pan-y;
}

.promo-banner__viewport,
.promo-banner__image {
    width: 100%;
    height: 100%;
}

.promo-banner__viewport {
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    border-radius: inherit;
}

.promo-banner__image {
    display: block;
    width: auto;
    max-width: 100%;
    object-fit: contain;
    user-select: none;
}

.promo-banner__arrow {
    position: absolute;
    z-index: 1;
    top: 50%;
    display: grid;
    width: 3rem;
    height: 3rem;
    place-items: center;
    padding: 0;
    color: #25364b;
    border: 0;
    border-radius: 50%;
    background: var(--banner-surface);
    box-shadow: 5px 5px 10px #aeb7c2, -5px -5px 10px rgb(255 255 255 / 86%);
    cursor: pointer;
    transform: translateY(-50%);
    transition: color 140ms ease, box-shadow 140ms ease, transform 140ms ease;
}

.promo-banner__arrow:hover {
    color: var(--banner-blue);
    box-shadow: 7px 7px 13px #aeb7c2, -6px -6px 12px rgb(255 255 255 / 90%);
}

.promo-banner__arrow:active {
    box-shadow: inset 4px 4px 8px #b8c0ca, inset -4px -4px 8px #fff;
}

.promo-banner__arrow:focus-visible,
.promo-banner__indicator:focus-visible {
    outline: 3px solid var(--banner-yellow);
    outline-offset: 3px;
}

.promo-banner__arrow svg {
    width: 1.5rem;
    height: 1.5rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.promo-banner__arrow--previous { left: 1.25rem; }
.promo-banner__arrow--next { right: 1.25rem; }

.promo-banner__indicators {
    position: absolute;
    z-index: 1;
    bottom: 1.1rem;
    left: 50%;
    display: flex;
    align-items: center;
    gap: .65rem;
    padding: .55rem .75rem;
    border-radius: 999px;
    background: var(--banner-surface);
    box-shadow: 4px 4px 9px #aeb7c2, -4px -4px 9px rgb(255 255 255 / 82%);
    transform: translateX(-50%);
}

.promo-banner__indicator {
    width: .65rem;
    height: .65rem;
    padding: 0;
    border: 0;
    border-radius: 999px;
    background: #aab4c0;
    cursor: pointer;
    transition: width 160ms ease, background-color 160ms ease, box-shadow 160ms ease;
}

.promo-banner__indicator--active {
    width: 1.45rem;
    background: var(--banner-blue);
    box-shadow: inset 1px 1px 2px rgb(0 0 0 / 18%);
}

.promo-banner-fade-enter-active,
.promo-banner-fade-leave-active { transition: opacity 220ms ease; }
.promo-banner-fade-enter-from,
.promo-banner-fade-leave-to { opacity: 0; }

@media (max-width: 1100px) {
    .promo-banner {
        height: clamp(16rem, 42vw, 25rem);
        border-radius: 1.1rem;
    }
}

@media (max-width: 767px) {
    .promo-banner {
        height: auto;
        aspect-ratio: 4 / 5;
        max-height: 72vh;
        border-radius: .9rem;
    }

    .promo-banner__arrow {
        width: 2.6rem;
        height: 2.6rem;
    }

    .promo-banner__arrow--previous { left: .8rem; }
    .promo-banner__arrow--next { right: .8rem; }
    .promo-banner__indicators { bottom: .8rem; }
}

@media (prefers-reduced-motion: reduce) {
    .promo-banner__arrow,
    .promo-banner__indicator,
    .promo-banner-fade-enter-active,
    .promo-banner-fade-leave-active { transition: none; }
}
</style>
