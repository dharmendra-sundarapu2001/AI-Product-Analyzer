import React from 'react';
import { CheckCircle, XCircle, AlertCircle, Star, ExternalLink } from 'lucide-react';

const AnalysisResults = ({ analysis }) => {
  if (!analysis) return null;

  const { product, analysis: analysisData, vendors, notable_insights, metadata } = analysis;

  const getSentimentColor = (sentiment) => {
    if (sentiment >= 4) return 'text-green-600';
    if (sentiment >= 3) return 'text-yellow-600';
    if (sentiment >= 2) return 'text-orange-600';
    return 'text-red-600';
  };

  const getSentimentText = (sentiment) => {
    if (sentiment >= 4) return 'Very Positive';
    if (sentiment >= 3) return 'Positive';
    if (sentiment >= 2) return 'Mixed';
    return 'Negative';
  };

  const getScoreColor = (score) => {
    if (score >= 80) return 'bg-green-100 text-green-800';
    if (score >= 60) return 'bg-yellow-100 text-yellow-800';
    return 'bg-red-100 text-red-800';
  };

  return (
    <div className="space-y-8">
      {/* Product Header */}
      <div className="card p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">{product.name}</h2>
        
        {product.description && (
          <p className="text-gray-600 mb-4">{product.description}</p>
        )}
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="font-semibold text-gray-700">Overall Sentiment</h3>
            <div className="flex items-center space-x-2 mt-1">
              <span className={`text-2xl font-bold ${getSentimentColor(analysisData.overall_sentiment)}`}>
                {analysisData.overall_sentiment.toFixed(1)}/5.0
              </span>
              <span className={`text-sm ${getSentimentColor(analysisData.overall_sentiment)}`}>
                {getSentimentText(analysisData.overall_sentiment)}
              </span>
            </div>
          </div>
          
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="font-semibold text-gray-700">Sources Analyzed</h3>
            <p className="text-2xl font-bold text-gray-900">{metadata.sources_analyzed}</p>
          </div>
          
          <div className="bg-gray-50 p-4 rounded-lg">
            <h3 className="font-semibold text-gray-700">Reviews Analyzed</h3>
            <p className="text-2xl font-bold text-gray-900">{metadata.reviews_analyzed}</p>
          </div>
        </div>
      </div>

      {/* Vendor Rankings */}
      <div className="card p-6">
        <h3 className="text-xl font-bold text-gray-900 mb-6">Vendor Rankings</h3>
        <div className="space-y-4">
          {vendors.map((vendor, index) => (
            <div key={vendor.name} className="border border-gray-200 rounded-lg p-6 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <span className="text-2xl font-bold text-gray-400">#{index + 1}</span>
                    <h4 className="text-lg font-semibold text-gray-900">{vendor.name}</h4>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${getScoreColor(vendor.score)}`}>
                      {vendor.score}/100
                    </span>
                  </div>
                  
                  <p className="text-gray-600 mb-4">{vendor.justification}</p>
                  
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
                    {vendor.offer.price && (
                      <div>
                        <span className="font-medium text-gray-700">Price:</span>
                        <p className="text-green-600 font-semibold">
                          {/* ✅ ENHANCED: Better currency display with proper symbol handling */}
                          {vendor.offer.symbol || (vendor.offer.currency === 'INR' ? '₹' : vendor.offer.currency === 'USD' ? '$' : vendor.offer.currency === 'GBP' ? '£' : vendor.offer.currency === 'EUR' ? '€' : '$')}{vendor.offer.price.toFixed(2)}
                          {vendor.offer.currency !== vendor.offer.symbol && (
                            <span className="text-sm text-gray-500 ml-1">{vendor.offer.currency}</span>
                          )}
                        </p>
                      </div>
                    )}
                    
                    <div>
                      <span className="font-medium text-gray-700">Availability:</span>
                      <p className="text-gray-900">{vendor.offer.availability || 'Unknown'}</p>
                    </div>
                    
                    <div>
                      <span className="font-medium text-gray-700">Shipping:</span>
                      <p className="text-gray-900">{vendor.offer.shipping || 'Not specified'}</p>
                    </div>
                    
                    <div>
                      <span className="font-medium text-gray-700">Return Policy:</span>
                      <p className="text-gray-900">{vendor.offer.return_policy || 'Not specified'}</p>
                    </div>
                  </div>
                </div>
                
                {/* Clickable vendor link - Navigate to actual product */}
                <div className="ml-4 flex flex-col items-center space-y-2">
                  <a
                    href={vendor.offer.url || vendor.url || `https://www.${vendor.name.toLowerCase().replace(/\s+/g, '')}.com`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    <span>View Product</span>
                    <ExternalLink className="h-4 w-4 ml-2" />
                  </a>
                  <span className="text-xs text-gray-500">#{index + 1} Best Option</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

        {/* Product Insights - Removed Product Overview */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Key Strengths */}
          <div className="card p-6">
            <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
              <CheckCircle className="h-6 w-6 text-green-600 mr-2" />
              Key Strengths
            </h3>
            
            {/* Show data source indication when no reviews are available */}
            {metadata.reviews_analyzed === 0 && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
                <div className="flex items-start">
                  <AlertCircle className="h-5 w-5 text-blue-600 mr-2 mt-0.5" />
                  <div>
                    <p className="text-blue-700 font-medium text-sm">Product Data Analysis</p>
                    <p className="text-blue-600 text-xs">
                      Strengths shown are based on product specifications and listings.
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            <div className="space-y-4">
              {analysisData.key_strengths && analysisData.key_strengths.length > 0 ? (
                analysisData.key_strengths.map((strength, index) => (
                  <div key={index} className="border-l-4 border-green-500 pl-4">
                    <h4 className="font-semibold text-gray-900">{strength.theme}</h4>
                    <p className="text-gray-600 text-sm">{strength.evidence}</p>
                    <p className="text-gray-400 text-xs mt-1">Source: {strength.source}</p>
                    
                    {/* Show badge for specification-based strengths */}
                    {strength.source.includes("Product") && metadata.reviews_analyzed === 0 && (
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-800 mt-2">
                        From Product Specs
                      </span>
                    )}
                  </div>
                ))
              ) : (
                <div className="text-gray-500 italic">
                  No key strengths identified yet. Analysis in progress...
                </div>
              )}
            </div>
          </div>

          {/* Areas of Concern */}
          <div className="card p-6">
            <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
              <XCircle className="h-6 w-6 text-red-600 mr-2" />
              Areas of Concern
            </h3>
            
            {/* Show data limitation warning when no reviews are available */}
            {metadata.reviews_analyzed === 0 && (
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 mb-4">
                <div className="flex items-start">
                  <AlertCircle className="h-5 w-5 text-yellow-600 mr-2 mt-0.5" />
                  <div>
                    <p className="text-yellow-700 font-medium text-sm">Limited Data Warning</p>
                    <p className="text-yellow-600 text-xs">
                      No customer reviews could be retrieved. Concerns shown are based on product analysis only.
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            <div className="space-y-4">
              {analysisData.key_weaknesses && analysisData.key_weaknesses.length > 0 ? (
                analysisData.key_weaknesses.map((weakness, index) => (
                  <div key={index} className="border-l-4 border-red-500 pl-4">
                    <h4 className="font-semibold text-gray-900">{weakness.theme}</h4>
                    <p className="text-gray-600 text-sm">{weakness.evidence}</p>
                    <p className="text-gray-400 text-xs mt-1">Source: {weakness.source}</p>
                    
                    {/* Show badge for data limitation concerns */}
                    {weakness.source === "Data Quality Assessment" && (
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-800 mt-2">
                        Data Limitation
                      </span>
                    )}
                  </div>
                ))
              ) : (
                <div className="text-gray-500 italic">
                  No significant concerns identified yet. Analysis in progress...
                </div>
              )}
            </div>
          </div>
        </div>

  {/* Notable Insights section removed as requested. */}

      {/* Data Quality */}
      <div className="card p-6">
        <h3 className="text-xl font-bold text-gray-900 mb-4">Data Quality Assessment</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <h4 className="font-semibold text-gray-700">Coverage</h4>
            <p className="text-gray-600">{analysisData.data_quality.coverage}</p>
          </div>
          
          <div>
            <h4 className="font-semibold text-gray-700">Potential Bias</h4>
            <p className="text-gray-600">{analysisData.data_quality.potential_bias || 'None identified'}</p>
          </div>
          
          <div>
            <h4 className="font-semibold text-gray-700">Risk Factors</h4>
            <p className="text-gray-600">{analysisData.data_quality.risk_factors || 'None identified'}</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AnalysisResults;
