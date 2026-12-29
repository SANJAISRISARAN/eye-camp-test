import apiClient from './apiClient';

export const reportService = {
  async list({ page = 1, pageSize = 20 } = {}) {
    const { data } = await apiClient.get('/reports', {
      params: { page, page_size: pageSize },
    });
    return data;
  },

  async getById(reportId) {
    const { data } = await apiClient.get(`/reports/${reportId}`);
    return data;
  },

  async generate({ predictionId, includeProbabilities = true, additionalNotes = '' }) {
    const { data } = await apiClient.post('/reports/generate', {
      prediction_id: predictionId,
      include_probabilities: includeProbabilities,
      additional_notes: additionalNotes || null,
    });
    return data;
  },

  async downloadPredictionPdf(predictionId) {
    const response = await apiClient.get(`/reports/prediction/${predictionId}/download-pdf`, {
      responseType: 'blob',
    });
    return response.data;
  },
};
