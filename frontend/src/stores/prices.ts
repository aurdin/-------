import { defineStore } from 'pinia'
import { getCurrentPrice, type CurrentPrice } from '../api/prices'

interface PricesState {
    currentPrices: Record<string, CurrentPrice | null>
    requestSequence: number
    loading: boolean
}

export const usePricesStore = defineStore('prices', {
    state: (): PricesState => ({
        currentPrices: {},
        requestSequence: 0,
        loading: false,
    }),

    actions: {
        async fetchCurrentPrices(articles: string[]) {
            const requestSequence = ++this.requestSequence
            const uniqueArticles = [...new Set(articles)]
            this.loading = true

            try {
                const results = await Promise.all(
                    uniqueArticles.map(async (article) => {
                        try {
                            const price = await getCurrentPrice(article)
                            return [
                                article,
                                price.price_id === null ? null : price,
                            ] as const
                        } catch {
                            return [article, null] as const
                        }
                    }),
                )

                if (requestSequence === this.requestSequence) {
                    this.currentPrices = {
                        ...this.currentPrices,
                        ...Object.fromEntries(results),
                    }
                }
            } finally {
                if (requestSequence === this.requestSequence) {
                    this.loading = false
                }
            }
        },
    },
})
