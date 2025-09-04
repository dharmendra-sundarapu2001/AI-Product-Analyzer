import React, { useState } from 'react';
import { Search } from 'lucide-react';

const ProductSearchForm = ({ onSubmit, loading = false }) => {
  const [productName, setProductName] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (productName.trim()) {
      onSubmit({ product_name: productName.trim() });
    }
  };

  return (
    <div className="card p-8 max-w-2xl mx-auto">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">
          Find the Best Product Deals
        </h2>
        <p className="text-gray-600">
          Enter a product name and let our AI analyze the market for you
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div>
          <label htmlFor="product-name" className="block text-sm font-medium text-gray-700 mb-2">
            Product Name
          </label>
          <div className="relative">
            <Search className="absolute left-3 top-3.5 h-5 w-5 text-gray-400" />
            <input
              id="product-name"
              type="text"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="e.g., iPhone 15 Pro, Samsung Galaxy S24, MacBook Air..."
              className="input-field pl-10"
              disabled={loading}
              required
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={loading || !productName.trim()}
          className="w-full btn-primary py-4 text-lg font-semibold disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? (
            <div className="flex items-center justify-center space-x-2">
              <div className="loading-spinner h-5 w-5"></div>
              <span>Analyzing Product...</span>
            </div>
          ) : (
            'Start Analysis'
          )}
        </button>
      </form>

      <div className="mt-8 text-center">
        <p className="text-sm text-gray-500">
          Our AI will analyze pricing, reviews, and vendor reputation to help you make the best decision
        </p>
      </div>
    </div>
  );
};

export default ProductSearchForm;
