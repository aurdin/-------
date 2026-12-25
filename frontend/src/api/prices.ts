import apiClient from './client'

export interface CurrentPrice {
    article: string
    amount: string
    currency: string
    price_id: number | null
}

export const getCurrentPrice = async (article: string) => {
    const response = await apiClient.get<CurrentPrice>('/prices/current/', {
        params: { article },
    })

    return response.data
}
