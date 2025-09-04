import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { LogOut, User, Plus } from 'lucide-react';
import AddProductModal from './AddProductModal';

const Header = () => {
  const { user, signOut, isAuthenticated } = useAuth();
  const [showAddProductModal, setShowAddProductModal] = useState(false);

  // Function to get user initials - FIXED to show only first letter
  const getUserInitials = (user) => {
    if (user.given_name) {
      return user.given_name.charAt(0).toUpperCase();
    } else if (user.name) {
      return user.name.charAt(0).toUpperCase();
    } else if (user.email) {
      return user.email.charAt(0).toUpperCase();
    }
    return 'U';
  };

  const handleProductAdded = (newProduct) => {
    console.log('Product added successfully:', newProduct);
    // You can add a toast notification here or refresh product lists
  };

  return (
    <>
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            {/* Logo */}
            <div className="flex items-center">
              <h1 className="text-xl font-bold text-gray-900">
                ProductAnalyzer AI
              </h1>
            </div>

            {/* Right side - Add Product Button and User Menu */}
            {isAuthenticated && user && (
              <div className="flex items-center space-x-4">
                {/* Add Product Button */}
                <button
                  onClick={() => setShowAddProductModal(true)}
                  className="flex items-center space-x-2 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors font-medium"
                >
                  <Plus className="h-4 w-4" />
                  <span>Add Product</span>
                </button>

                {/* User Profile Section */}
                <div className="flex items-center space-x-2">
                  {/* Profile Picture - ALWAYS show initial letter, not Google image */}
                  <div className="h-8 w-8 rounded-full bg-blue-600 flex items-center justify-center text-white font-semibold text-sm">
                    {getUserInitials(user)}
                  </div>
                  {/* User name display */}
                  <span className="text-sm font-medium text-gray-700">
                    {user.given_name || user.name?.split(' ')[0] || 'User'}
                  </span>
                </div>
                
                <button
                  onClick={signOut}
                  className="flex items-center space-x-1 text-gray-600 hover:text-gray-900 transition-colors"
                >
                  <LogOut className="h-4 w-4" />
                  <span className="text-sm">Sign out</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Add Product Modal */}
      <AddProductModal
        isOpen={showAddProductModal}
        onClose={() => setShowAddProductModal(false)}
        onProductAdded={handleProductAdded}
      />
    </>
  );
};

export default Header;
