import { defineStore } from 'pinia'
import {
    getCatalogFilters,
    getProduct,
    getProducts,
    type CatalogFilters,
    type Product,
    type ProductListParams,
} from '../api/catalog'

interface CatalogState {
    products: Product[]
    productsTotal: number
    currentPage: number
    filters: CatalogFilters | null
    selectedProduct: Product | null
    productRequestSequence: number
    loading: boolean
    loadingProduct: boolean
    loadingFilters: boolean
    error: string | null
    filtersError: string | null
    productError: string | null
    message: string | null
}

export const useCatalogStore = defineStore('catalog', {
    state: (): CatalogState => ({
        products: [],
        productsTotal: 0,
        currentPage: 1,
        filters: null,
        selectedProduct: null,
        productRequestSequence: 0,

        loading: false,
        loadingProduct: false,
        loadingFilters: false,

        error: null,
        filtersError: null,
        productError: null,

        message: null,
    }),

    getters: {
        productsCount: (state) => state.productsTotal,

        isEmpty: (state) => state.products.length === 0,

        hasFilters: (state) => state.filters !== null,
    },

    actions: {
        async fetchProducts(params?: ProductListParams) {
            this.loading = true
            this.error = null
            this.message = null

            try {
                const response = await getProducts(params)

                this.products = response.results
                this.productsTotal = response.count
                this.currentPage = params?.page ?? 1
                this.message = response.message

                return this.products
            } catch (error) {
                this.error = 'Не удалось загрузить товары.'
                throw error
            } finally {
                this.loading = false
            }
        },

        async fetchProduct(businessCode: string) {
            const requestSequence = ++this.productRequestSequence
            this.loadingProduct = true
            this.productError = null
            this.selectedProduct = null

            try {
                const product = await getProduct(businessCode)

                if (requestSequence === this.productRequestSequence) {
                    this.selectedProduct = product
                }

                return product
            } catch (error) {
                if (requestSequence === this.productRequestSequence) {
                    this.productError = 'Не удалось загрузить товар.'
                }
                throw error
            } finally {
                if (requestSequence === this.productRequestSequence) {
                    this.loadingProduct = false
                }
            }
        },

        async fetchFilters() {
            this.loadingFilters = true
            this.filtersError = null

            try {
                this.filters = await getCatalogFilters()
                return this.filters
            } catch (error) {
                this.filtersError = 'Не удалось загрузить фильтры каталога.'
                throw error
            } finally {
                this.loadingFilters = false
            }
        },

        clearSelectedProduct() {
            this.productRequestSequence += 1
            this.selectedProduct = null
            this.loadingProduct = false
            this.productError = null
        },

        clearErrors() {
            this.error = null
            this.filtersError = null
            this.productError = null
        },
    },
})
