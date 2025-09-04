import apiClient from './api';

export const productAnalysisService = {
  // Start product analysis
  startAnalysis: async (productData) => {
    const response = await apiClient.post('/analysis/start', productData);
    return response.data;
  },

  // Get analysis status
  getAnalysisStatus: async (sessionId) => {
    const response = await apiClient.get(`/analysis/status/${sessionId}`);
    return response.data;
  },

  // Get analysis results
  getAnalysisResults: async (sessionId) => {
    const response = await apiClient.get(`/analysis/results/${sessionId}`);
    return response.data;
  },

  // List all analyses (for debugging)
  listAnalyses: async (limit = 10, offset = 0) => {
    const response = await apiClient.get(`/analysis/?limit=${limit}&offset=${offset}`);
    return response.data;
  },

  // Ask follow-up question using RAG (Retrieval-Augmented Generation)
  askQuestion: async (questionData) => {
    const response = await apiClient.post('/conversation/rag-chat', questionData);
    return response.data;
  },

  // Legacy follow-up question (fallback)
  askQuestionLegacy: async (questionData) => {
    const response = await apiClient.post('/conversation/ask', questionData);
    return response.data;
  },

  // Get conversation history
  getConversationHistory: async (sessionId) => {
    const response = await apiClient.get(`/conversation/history/${sessionId}`);
    return response.data;
  },
};

export default productAnalysisService;
