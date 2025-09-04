import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useApp } from '../context/AppContext';
import Header from '../components/Header';
import ProductSearchForm from '../components/ProductSearchForm';
import AnalysisResults from '../components/AnalysisResults';
import ConversationPanel from '../components/ConversationPanel';
import ProductList from '../components/ProductList';
import LoadingSpinner from '../components/LoadingSpinner';
import { productAnalysisService } from '../services/productAnalysis';
import { Clock, RefreshCw, Search, Package, BarChart3 } from 'lucide-react';

const Dashboard = () => {
  const { user, isAuthenticated } = useAuth();
  const { 
    currentAnalysis, 
    setCurrentAnalysis, 
    analysisHistory, 
    addAnalysisToHistory,
    loading, 
    setLoading,
    error,
    setError,
    clearError
  } = useApp();

  const [activeTab, setActiveTab] = useState('analysis');
  const [analysisStatus, setAnalysisStatus] = useState(null);
  const [pollingInterval, setPollingInterval] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) {
      window.location.href = '/';
    }
  }, [isAuthenticated]);

  const startAnalysis = async (productData) => {
    try {
      setLoading(true);
      setError(null);
      setCurrentAnalysis(null);

      const response = await productAnalysisService.startAnalysis(productData);
      setAnalysisStatus({
        session_id: response.session_id,
        status: 'processing',
        progress: 0,
        message: 'Starting analysis...'
      });

      // Start polling for status updates
      const interval = setInterval(async () => {
        try {
          const statusResponse = await productAnalysisService.getAnalysisStatus(response.session_id);
          setAnalysisStatus(statusResponse);

          if (statusResponse.status === 'completed') {
            clearInterval(interval);
            const results = await productAnalysisService.getAnalysisResults(response.session_id);
            setCurrentAnalysis(results);
            addAnalysisToHistory(results);
            setAnalysisStatus(null);
            setLoading(false);
          } else if (statusResponse.status === 'failed') {
            clearInterval(interval);
            setError('Analysis failed. Please try again.');
            setAnalysisStatus(null);
            setLoading(false);
          }
        } catch (err) {
          console.error('Error polling status:', err);
        }
      }, 3000); // Poll every 3 seconds

      setPollingInterval(interval);

    } catch (err) {
      console.error('Error starting analysis:', err);
      setError('Failed to start analysis. Please try again.');
      setLoading(false);
    }
  };

  const handleAskQuestion = async (questionData) => {
    return await productAnalysisService.askQuestion(questionData);
  };

  const loadPreviousAnalysis = async (sessionId) => {
    try {
      setLoading(true);
      const results = await productAnalysisService.getAnalysisResults(sessionId);
      setCurrentAnalysis(results);
      setActiveTab('analysis'); // Switch to analysis tab
      setLoading(false);
    } catch (err) {
      console.error('Error loading analysis:', err);
      setError('Failed to load analysis results.');
      setLoading(false);
    }
  };

  const startNewAnalysis = () => {
    if (pollingInterval) {
      clearInterval(pollingInterval);
      setPollingInterval(null);
    }
    setCurrentAnalysis(null);
    setAnalysisStatus(null);
    clearError();
  };

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner text="Loading..." />
      </div>
    );
  }

  const tabs = [
    { id: 'analysis', name: 'Product Analysis', icon: Search },
    { id: 'catalog', name: 'Product Catalog', icon: Package },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            Welcome back, {user?.given_name || user?.name}!
          </h2>
          <p className="text-gray-600">
            Analyze products, manage your catalog, and find the best deals with AI-powered insights.
          </p>
        </div>

        {/* Tab Navigation */}
        <div className="mb-8">
          <nav className="flex space-x-8" aria-label="Tabs">
            {tabs.map((tab) => {
              const IconComponent = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center space-x-2 py-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <IconComponent className="h-5 w-5" />
                  <span>{tab.name}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Error Display */}
        {error && (
          <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4">
            <div className="flex justify-between items-center">
              <p className="text-red-800">{error}</p>
              <button
                onClick={clearError}
                className="text-red-600 hover:text-red-800"
              >
                ×
              </button>
            </div>
          </div>
        )}

        {/* Tab Content */}
        {activeTab === 'analysis' && (
          <>
            {/* Analysis Status */}
            {analysisStatus && (
              <div className="mb-6 card p-6">
                <div className="flex items-center space-x-4">
                  <div className="loading-spinner h-6 w-6"></div>
                  <div className="flex-1">
                    <h3 className="font-semibold text-gray-900">
                      {analysisStatus.message}
                    </h3>
                    <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                        style={{ width: `${(analysisStatus.progress || 0) * 100}%` }}
                      ></div>
                    </div>
                    <p className="text-sm text-gray-600 mt-1">
                      This may take 1-2 minutes depending on data availability
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Main Content */}
            {!currentAnalysis && !loading && !analysisStatus && (
              <div className="space-y-8">
                {/* Search Form */}
                <ProductSearchForm onSubmit={startAnalysis} loading={loading} />

                {/* Analysis History */}
                {analysisHistory.length > 0 && (
                  <div className="card p-6">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-xl font-bold text-gray-900 flex items-center">
                        <Clock className="h-6 w-6 text-gray-600 mr-2" />
                        Recent Analyses
                      </h3>
                    </div>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {analysisHistory.map((analysis) => (
                        <div
                          key={analysis.session_id}
                          className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 cursor-pointer transition-colors"
                          onClick={() => loadPreviousAnalysis(analysis.session_id)}
                        >
                          <h4 className="font-semibold text-gray-900 mb-1">
                            {analysis.product.name}
                          </h4>
                          <p className="text-sm text-gray-600 mb-2">
                            {analysis.vendors?.length || 0} vendors • {analysis.metadata.reviews_analyzed} reviews
                          </p>
                          <p className="text-xs text-gray-400">
                            {new Date(analysis.metadata.query_time).toLocaleDateString()}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Analysis Results */}
            {currentAnalysis && (
              <div className="space-y-8">
                {/* Header with New Analysis Button */}
                <div className="flex justify-between items-center">
                  <h3 className="text-2xl font-bold text-gray-900">Analysis Results</h3>
                  <button
                    onClick={startNewAnalysis}
                    className="btn-secondary flex items-center space-x-2"
                  >
                    <RefreshCw className="h-4 w-4" />
                    <span>New Analysis</span>
                  </button>
                </div>

                {/* Results and Conversation */}
                <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
                  <div className="xl:col-span-2">
                    <AnalysisResults analysis={currentAnalysis} />
                  </div>
                  
                  <div className="xl:col-span-1">
                    <ConversationPanel
                      sessionId={currentAnalysis.session_id}
                      onAskQuestion={handleAskQuestion}
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Loading State */}
            {loading && !analysisStatus && (
              <div className="flex justify-center py-16">
                <LoadingSpinner size="large" text="Processing your request..." />
              </div>
            )}
          </>
        )}

        {/* Product Catalog Tab */}
        {activeTab === 'catalog' && (
          <ProductList />
        )}
      </main>
    </div>
  );
};

export default Dashboard;
