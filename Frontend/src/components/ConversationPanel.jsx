import React, { useState } from 'react';
import { Send, MessageCircle } from 'lucide-react';
import LoadingSpinner from './LoadingSpinner';

const ConversationPanel = ({ sessionId, onAskQuestion }) => {
  const [question, setQuestion] = useState('');
  const [conversation, setConversation] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!question.trim() || loading) return;

    const userMessage = { role: 'user', content: question, timestamp: new Date() };
    setConversation(prev => [...prev, userMessage]);
    
    const currentQuestion = question;
    setQuestion('');
    setLoading(true);

    try {
      const response = await onAskQuestion({
        session_id: sessionId,
        question: currentQuestion
      });

      // Handle both RAG response format and legacy format
      const assistantMessage = {
        role: 'assistant',
        content: response.answer || response.content,
        evidence: response.sources || response.evidence || [],
        confidence: response.confidence,
        timestamp: new Date(),
        context_used: response.context_used || 0
      };

      setConversation(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error asking question:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, I encountered an error while processing your question. Please try again.',
        timestamp: new Date()
      };
      setConversation(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const suggestedQuestions = [
    "What do customers say about the product quality?",
    "Which vendor has the best price for this product?",
    "What are the main strengths of this product?",
    "Are there any areas of concern I should know about?",
    "How is the customer service from the recommended vendors?",
    "What's the price range across different vendors?",
    "Which vendor offers the fastest delivery?",
    "What do reviews say about build quality and durability?"
  ];

  return (
    <div className="card p-6">
      <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
        <MessageCircle className="h-6 w-6 text-blue-600 mr-2" />
        Ask Follow-up Questions
      </h3>

      {/* Conversation History */}
      <div className="h-64 overflow-y-auto mb-4 border border-gray-200 rounded-lg p-4 bg-gray-50">
        {conversation.length === 0 ? (
          <div className="text-center text-gray-500 py-8">
            <MessageCircle className="h-12 w-12 mx-auto mb-2 text-gray-300" />
            <p>Ask me anything about this product analysis!</p>
          </div>
        ) : (
          <div className="space-y-4">
            {conversation.map((message, index) => (
              <div
                key={index}
                className={`${
                  message.role === 'user' ? 'ml-8' : 'mr-8'
                }`}
              >
                <div
                  className={`rounded-lg p-3 ${
                    message.role === 'user'
                      ? 'bg-blue-600 text-white ml-auto'
                      : 'bg-white border border-gray-200'
                  }`}
                >
                  <p className="text-sm">{message.content}</p>
                  
                  {message.evidence && message.evidence.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-gray-200">
                      <p className="text-xs text-gray-500 mb-1">
                        {message.context_used ? `Sources (${message.context_used} contexts used):` : 'Supporting evidence:'}
                      </p>
                      {message.evidence.map((evidence, evidenceIndex) => (
                        <div key={evidenceIndex} className="text-xs text-gray-600 mb-1">
                          {/* Handle RAG source format */}
                          {evidence.product_name ? (
                            <div>
                              <span className="font-medium">📊 {evidence.product_name}</span>
                              {evidence.relevance && (
                                <span className="text-gray-400"> (relevance: {evidence.relevance})</span>
                              )}
                              {evidence.session_id && (
                                <div className="text-xs text-gray-400">Session: {evidence.session_id}</div>
                              )}
                            </div>
                          ) : (
                            /* Handle legacy evidence format */
                            <div>
                              <span className="font-medium">"{evidence.content}"</span>
                              <span className="text-gray-400"> - {evidence.source}</span>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                  
                  {message.confidence && (
                    <div className="text-xs text-gray-400 mt-1">
                      Confidence: {(message.confidence * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
                
                <p className="text-xs text-gray-400 mt-1 text-right">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            ))}
            
            {loading && (
              <div className="mr-8">
                <div className="bg-white border border-gray-200 rounded-lg p-3">
                  <LoadingSpinner size="small" text="Thinking..." />
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Question Input */}
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex space-x-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about vendors, pricing, reviews, or product features..."
            className="flex-1 input-field"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={!question.trim() || loading}
            className="btn-primary px-4 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </form>

      {/* Suggested Questions */}
      {conversation.length === 0 && (
        <div className="mt-4">
          <p className="text-sm text-gray-600 mb-2">Suggested questions:</p>
          <div className="flex flex-wrap gap-2">
            {suggestedQuestions.map((suggested, index) => (
              <button
                key={index}
                onClick={() => setQuestion(suggested)}
                className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1 rounded-full transition-colors"
                disabled={loading}
              >
                {suggested}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ConversationPanel;
