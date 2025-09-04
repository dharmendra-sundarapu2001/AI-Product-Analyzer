import { apiCall } from './api';

export const productManagementAPI = {
    // Get all categories for dropdown
    getCategories: async () => {
        return apiCall('/products/categories', 'GET');
    },

    // Get all brands, optionally filtered by category
    getBrands: async (categoryId = null) => {
        const params = categoryId ? `?category_id=${categoryId}` : '';
        return apiCall(`/products/brands${params}`, 'GET');
    },

    // Add a new product
    addProduct: async (productData) => {
        console.log('🚀 ProductManagement: addProduct called with data:', productData);
        console.log('🚀 ProductManagement: About to call apiCall with /products/add');
        console.log('🚀 ProductManagement: Token check before API call:', localStorage.getItem('auth_token') ? 'Token exists' : 'No token');
        return apiCall('/products/add', 'POST', productData);
    },

    // Get products with optional filtering
    getProducts: async (filters = {}) => {
        const params = new URLSearchParams();
        
        if (filters.category_id) params.append('category_id', filters.category_id);
        if (filters.brand_id) params.append('brand_id', filters.brand_id);
        if (filters.search) params.append('search', filters.search);
        if (filters.skip) params.append('skip', filters.skip);
        if (filters.limit) params.append('limit', filters.limit);
        
        const queryString = params.toString();
        return apiCall(`/products/${queryString ? `?${queryString}` : ''}`, 'GET');
    },

    // Get a specific product by ID
    getProduct: async (productId) => {
        return apiCall(`/products/${productId}`, 'GET');
    },

    // Update a product
    updateProduct: async (productId, productData) => {
        return apiCall(`/products/${productId}`, 'PUT', productData);
    },

    // Delete a product (soft delete - mark as inactive)
    deleteProduct: async (productId) => {
        return apiCall(`/products/${productId}`, 'DELETE');
    },

    // Bulk import products
    bulkImportProducts: async (productsData) => {
        return apiCall('/products/bulk-import', 'POST', { products: productsData });
    },

    // Validate product data before adding
    validateProduct: async (productData) => {
        return apiCall('/products/validate', 'POST', productData);
    },

    // Get product catalog statistics
    getProductStats: async () => {
        return apiCall('/products/stats', 'GET');
    },

    // Search products with advanced filters
    searchProducts: async (searchRequest) => {
        return apiCall('/products/search', 'POST', searchRequest);
    }
};
