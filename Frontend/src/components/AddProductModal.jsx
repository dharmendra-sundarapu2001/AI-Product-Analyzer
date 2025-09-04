import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { productManagementAPI } from '../services/productManagement';

const AddProductModal = ({ isOpen, onClose, onProductAdded }) => {
    const { user } = useAuth();
    const [formData, setFormData] = useState({
        name: '',
        category_id: '',
        brand_id: '',
        description: '',
        specifications: {},
        colors: '',
        sizes: '',
        base_price: '',
        currency: 'INR',
        model: '',
        sku: '',
        launch_date: '',
        key_strengths: [],
        areas_of_concern: []
    });

    const [categories, setCategories] = useState([]);
    const [brands, setBrands] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [specificationFields, setSpecificationFields] = useState([{ key: '', value: '' }]);
    const [strengthInput, setStrengthInput] = useState('');
    const [concernInput, setConcernInput] = useState('');

    // Load categories and brands on component mount
    useEffect(() => {
        if (isOpen) {
            loadCategories();
            loadBrands();
        }
    }, [isOpen]);

    const loadCategories = async () => {
        try {
            const categoriesData = await productManagementAPI.getCategories();
            setCategories(categoriesData);
        } catch (error) {
            console.error('Failed to load categories:', error);
        }
    };

    const loadBrands = async () => {
        try {
            const brandsData = await productManagementAPI.getBrands();
            setBrands(brandsData);
        } catch (error) {
            console.error('Failed to load brands:', error);
        }
    };

    const handleInputChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleSpecificationChange = (index, field, value) => {
        const updatedSpecs = [...specificationFields];
        updatedSpecs[index][field] = value;
        setSpecificationFields(updatedSpecs);
        
        // Update formData specifications
        const specs = {};
        updatedSpecs.forEach(spec => {
            if (spec.key && spec.value) {
                specs[spec.key] = spec.value;
            }
        });
        setFormData(prev => ({ ...prev, specifications: specs }));
    };

    const addSpecificationField = () => {
        setSpecificationFields(prev => [...prev, { key: '', value: '' }]);
    };

    const removeSpecificationField = (index) => {
        const updatedSpecs = specificationFields.filter((_, i) => i !== index);
        setSpecificationFields(updatedSpecs);
        
        // Update formData specifications
        const specs = {};
        updatedSpecs.forEach(spec => {
            if (spec.key && spec.value) {
                specs[spec.key] = spec.value;
            }
        });
        setFormData(prev => ({ ...prev, specifications: specs }));
    };

    const addStrength = () => {
        if (strengthInput.trim()) {
            setFormData(prev => ({
                ...prev,
                key_strengths: [...prev.key_strengths, strengthInput.trim()]
            }));
            setStrengthInput('');
        }
    };

    const removeStrength = (index) => {
        setFormData(prev => ({
            ...prev,
            key_strengths: prev.key_strengths.filter((_, i) => i !== index)
        }));
    };

    const addConcern = () => {
        if (concernInput.trim()) {
            setFormData(prev => ({
                ...prev,
                areas_of_concern: [...prev.areas_of_concern, concernInput.trim()]
            }));
            setConcernInput('');
        }
    };

    const removeConcern = (index) => {
        setFormData(prev => ({
            ...prev,
            areas_of_concern: prev.areas_of_concern.filter((_, i) => i !== index)
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError('');

        try {
            // Validate required fields
            if (!formData.name || !formData.category_id || !formData.brand_id) {
                throw new Error('Name, Category, and Brand are required fields');
            }

            // Convert string IDs to integers
            const submitData = {
                ...formData,
                category_id: parseInt(formData.category_id),
                brand_id: parseInt(formData.brand_id),
                base_price: formData.base_price ? parseFloat(formData.base_price) : null,
                launch_date: formData.launch_date || null
            };

            const result = await productManagementAPI.addProduct(submitData);
            
            // Notify parent component
            if (onProductAdded) {
                onProductAdded(result);
            }

            // Reset form
            resetForm();
            onClose();

        } catch (error) {
            console.error('Error adding product:', error);
            setError(error.message || 'Failed to add product. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    const resetForm = () => {
        setFormData({
            name: '',
            category_id: '',
            brand_id: '',
            description: '',
            specifications: {},
            colors: '',
            sizes: '',
            base_price: '',
            currency: 'INR',
            model: '',
            sku: '',
            launch_date: '',
            key_strengths: [],
            areas_of_concern: []
        });
        setSpecificationFields([{ key: '', value: '' }]);
        setStrengthInput('');
        setConcernInput('');
        setError('');
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
                {/* Header */}
                <div className="flex items-center justify-between p-6 border-b border-gray-200">
                    <h2 className="text-2xl font-bold text-gray-900">Add New Product</h2>
                    <button
                        onClick={onClose}
                        className="text-gray-400 hover:text-gray-600 transition-colors"
                    >
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit} className="p-6 space-y-6">
                    {error && (
                        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-md">
                            {error}
                        </div>
                    )}

                    {/* Basic Information */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Product Name <span className="text-red-500">*</span>
                            </label>
                            <input
                                type="text"
                                name="name"
                                value={formData.name}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                required
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Category <span className="text-red-500">*</span>
                            </label>
                            <select
                                name="category_id"
                                value={formData.category_id}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                required
                            >
                                <option value="">Select Category</option>
                                {categories.map(category => (
                                    <option key={category.id} value={category.id}>
                                        {category.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Brand <span className="text-red-500">*</span>
                            </label>
                            <select
                                name="brand_id"
                                value={formData.brand_id}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                required
                            >
                                <option value="">Select Brand</option>
                                {brands.map(brand => (
                                    <option key={brand.id} value={brand.id}>
                                        {brand.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Model
                            </label>
                            <input
                                type="text"
                                name="model"
                                value={formData.model}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                SKU
                            </label>
                            <input
                                type="text"
                                name="sku"
                                value={formData.sku}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    Base Price
                                </label>
                                <input
                                    type="number"
                                    name="base_price"
                                    value={formData.base_price}
                                    onChange={handleInputChange}
                                    min="0"
                                    step="0.01"
                                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    Currency
                                </label>
                                <select
                                    name="currency"
                                    value={formData.currency}
                                    onChange={handleInputChange}
                                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                >
                                    <option value="INR">INR</option>
                                    <option value="USD">USD</option>
                                    <option value="EUR">EUR</option>
                                    <option value="GBP">GBP</option>
                                </select>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Launch Date
                            </label>
                            <input
                                type="date"
                                name="launch_date"
                                value={formData.launch_date}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                        </div>
                    </div>

                    {/* Description */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Description
                        </label>
                        <textarea
                            name="description"
                            value={formData.description}
                            onChange={handleInputChange}
                            rows="3"
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    {/* Colors and Sizes */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Available Colors (comma-separated)
                            </label>
                            <input
                                type="text"
                                name="colors"
                                value={formData.colors}
                                onChange={handleInputChange}
                                placeholder="Red, Blue, Black, White"
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Available Sizes (comma-separated)
                            </label>
                            <input
                                type="text"
                                name="sizes"
                                value={formData.sizes}
                                onChange={handleInputChange}
                                placeholder="S, M, L, XL"
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                        </div>
                    </div>

                    {/* Specifications */}
                    <div>
                        <div className="flex items-center justify-between mb-3">
                            <label className="block text-sm font-medium text-gray-700">
                                Specifications
                            </label>
                            <button
                                type="button"
                                onClick={addSpecificationField}
                                className="text-sm text-blue-600 hover:text-blue-700"
                            >
                                + Add Specification
                            </button>
                        </div>
                        
                        {specificationFields.map((spec, index) => (
                            <div key={index} className="flex gap-3 mb-2">
                                <input
                                    type="text"
                                    placeholder="Property (e.g., RAM)"
                                    value={spec.key}
                                    onChange={(e) => handleSpecificationChange(index, 'key', e.target.value)}
                                    className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                                <input
                                    type="text"
                                    placeholder="Value (e.g., 8GB)"
                                    value={spec.value}
                                    onChange={(e) => handleSpecificationChange(index, 'value', e.target.value)}
                                    className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                                {specificationFields.length > 1 && (
                                    <button
                                        type="button"
                                        onClick={() => removeSpecificationField(index)}
                                        className="px-3 py-2 text-red-600 hover:text-red-700"
                                    >
                                        ×
                                    </button>
                                )}
                            </div>
                        ))}
                    </div>

                    {/* Key Strengths */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Key Strengths
                        </label>
                        <div className="flex gap-2 mb-2">
                            <input
                                type="text"
                                value={strengthInput}
                                onChange={(e) => setStrengthInput(e.target.value)}
                                placeholder="Enter a key strength"
                                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                onKeyPress={(e) => {
                                    if (e.key === 'Enter') {
                                        e.preventDefault();
                                        addStrength();
                                    }
                                }}
                            />
                            <button
                                type="button"
                                onClick={addStrength}
                                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                            >
                                Add
                            </button>
                        </div>
                        <div className="flex flex-wrap gap-2">
                            {formData.key_strengths.map((strength, index) => (
                                <span
                                    key={index}
                                    className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm flex items-center"
                                >
                                    {strength}
                                    <button
                                        type="button"
                                        onClick={() => removeStrength(index)}
                                        className="ml-2 text-green-600 hover:text-green-800"
                                    >
                                        ×
                                    </button>
                                </span>
                            ))}
                        </div>
                    </div>

                    {/* Areas of Concern */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Areas of Concern
                        </label>
                        <div className="flex gap-2 mb-2">
                            <input
                                type="text"
                                value={concernInput}
                                onChange={(e) => setConcernInput(e.target.value)}
                                placeholder="Enter an area of concern"
                                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                                onKeyPress={(e) => {
                                    if (e.key === 'Enter') {
                                        e.preventDefault();
                                        addConcern();
                                    }
                                }}
                            />
                            <button
                                type="button"
                                onClick={addConcern}
                                className="px-4 py-2 bg-orange-600 text-white rounded-md hover:bg-orange-700 transition-colors"
                            >
                                Add
                            </button>
                        </div>
                        <div className="flex flex-wrap gap-2">
                            {formData.areas_of_concern.map((concern, index) => (
                                <span
                                    key={index}
                                    className="bg-orange-100 text-orange-800 px-3 py-1 rounded-full text-sm flex items-center"
                                >
                                    {concern}
                                    <button
                                        type="button"
                                        onClick={() => removeConcern(index)}
                                        className="ml-2 text-orange-600 hover:text-orange-800"
                                    >
                                        ×
                                    </button>
                                </span>
                            ))}
                        </div>
                    </div>

                    {/* Submit Buttons */}
                    <div className="flex gap-4 pt-6 border-t border-gray-200">
                        <button
                            type="button"
                            onClick={onClose}
                            className="flex-1 px-6 py-3 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors"
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            disabled={loading}
                            className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                        >
                            {loading ? 'Adding Product...' : 'Add Product'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default AddProductModal;
