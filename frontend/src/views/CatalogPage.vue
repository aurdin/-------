<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useCartStore } from '../stores/cart'
import { useCatalogStore } from '../stores/catalog'
import { usePricesStore } from '../stores/prices'
import { RouterLink } from 'vue-router'

const catalogStore = useCatalogStore()
const cartStore = useCartStore()
const pricesStore = usePricesStore()

const search = ref('')
const selectedCategory = ref<number | undefined>(undefined)
const selectedGroup = ref<number | undefined>(undefined)
const selectedType = ref<number | undefined>(undefined)
const pageSize = 24
const totalPages = () => Math.max(1, Math.ceil(catalogStore.productsCount / pageSize))

const productImage = (product: (typeof catalogStore.products)[number]) =>
    product.images.find((image) => image.status && image.image)?.image ?? null

const formatPrice = (article: string) => {
    const price = pricesStore.currentPrices[article]

    if (!price) {
        return '—'
    }

    const amount = Number(price.amount)

    if (!Number.isFinite(amount)) {
        return '—'
    }

    return new Intl.NumberFormat('uk-UA', {
        style: 'currency',
        currency: 'UAH',
    }).format(amount)
}

const loadProducts = async (page = 1) => {
    const value = search.value.trim()

    await catalogStore.fetchProducts({
        page,
        page_size: pageSize,
        ...(value ? { search: value } : {}),
        ...(selectedCategory.value
            ? { category: selectedCategory.value }
            : {}),
        ...(selectedGroup.value
            ? { group: selectedGroup.value }
            : {}),
        ...(selectedType.value
            ? { type: selectedType.value }
            : {}),
    })

    await pricesStore.fetchCurrentPrices(
        catalogStore.products.map((product) => product.article),
    )
}

const addToCart = async (productId: number) => {
    await cartStore.addItem({
        product_id: productId,
        quantity: 1,
    })
}

const clearFilters = async () => {
    search.value = ''
    selectedCategory.value = undefined
    selectedGroup.value = undefined
    selectedType.value = undefined

    await loadProducts()
}

onMounted(async () => {
    await catalogStore.fetchFilters()
    await loadProducts()
})
</script>

<template>
    <main>
        <h1>Каталог</h1>

        <section>
            <h2>Поиск и фильтры</h2>

            <form @submit.prevent="loadProducts()">
                <div>
                    <label for="catalog-search">
                        Поиск
                    </label>

                    <input id="catalog-search" v-model="search" type="search"
                        placeholder="Артикул, тип, модель, бренд...">
                </div>

                <div v-if="catalogStore.filters">
                    <label for="catalog-category">
                        Категория
                    </label>

                    <select id="catalog-category" v-model="selectedCategory">
                        <option :value="undefined">
                            Все категории
                        </option>

                        <option v-for="item in catalogStore.filters.categories" :key="item.id" :value="item.id">
                            {{ item.name }}
                        </option>
                    </select>
                </div>

                <div v-if="catalogStore.filters">
                    <label for="catalog-group">
                        Группа
                    </label>

                    <select id="catalog-group" v-model="selectedGroup">
                        <option :value="undefined">
                            Все группы
                        </option>

                        <option v-for="item in catalogStore.filters.groups" :key="item.id" :value="item.id">
                            {{ item.name }}
                        </option>
                    </select>
                </div>

                <div v-if="catalogStore.filters">
                    <label for="catalog-type">
                        Тип
                    </label>

                    <select id="catalog-type" v-model="selectedType">
                        <option :value="undefined">
                            Все типы
                        </option>

                        <option v-for="item in catalogStore.filters.types" :key="item.id" :value="item.id">
                            {{ item.name }}
                        </option>
                    </select>
                </div>

                <button type="submit" :disabled="catalogStore.loading">
                    Найти
                </button>

                <button type="button" :disabled="catalogStore.loading" @click="clearFilters">
                    Сбросить
                </button>
            </form>
        </section>

        <p v-if="catalogStore.loading">
            Загрузка товаров...
        </p>

        <template v-else>
            <p>
                Найдено товаров:
                {{ catalogStore.productsCount }}
            </p>

            <p v-if="catalogStore.message">
                {{ catalogStore.message }}
            </p>

            <section v-if="!catalogStore.isEmpty">
                <article v-for="product in catalogStore.products" :key="product.id">
                    <RouterLink :to="`/catalog/products/${encodeURIComponent(product.prd_code)}`">
                        <img v-if="productImage(product)" :src="productImage(product) ?? undefined"
                            :alt="product.name">

                        <h2>
                            {{ product.name }}
                        </h2>
                    </RouterLink>

                    <p>
                        Артикул:
                        {{ product.article }}
                    </p>

                    <p>
                        Цена:
                        {{ formatPrice(product.article) }}
                    </p>

                    <button type="button" :disabled="cartStore.loading" @click="addToCart(product.id)">
                        Добавить в корзину
                    </button>
                </article>
            </section>

            <nav v-if="catalogStore.productsCount > pageSize" aria-label="Страницы каталога">
                <button type="button" :disabled="catalogStore.loading || catalogStore.currentPage <= 1"
                    @click="loadProducts(catalogStore.currentPage - 1)">
                    Назад
                </button>
                <span>Страница {{ catalogStore.currentPage }} из {{ totalPages() }}</span>
                <button type="button" :disabled="catalogStore.loading || catalogStore.currentPage >= totalPages()"
                    @click="loadProducts(catalogStore.currentPage + 1)">
                    Далее
                </button>
            </nav>
        </template>

        <p v-if="catalogStore.error">
            Ошибка:
            {{ catalogStore.error }}
        </p>

        <p v-if="catalogStore.filtersError">
            Ошибка фильтров:
            {{ catalogStore.filtersError }}
        </p>

        <p v-if="cartStore.error">
            Ошибка корзины:
            {{ cartStore.error }}
        </p>
    </main>
</template>
