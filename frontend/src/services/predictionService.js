import apiClient from './apiClient';
import { getLocalTzOffsetMinutes } from '../constants/appointments';

export const predictionService = {
  async list({
    patientId,
    predictedClass,
    minClass,
    reviewStatus,
    dateFrom,
    dateTo,
    page = 1,
    pageSize = 20,
  } = {}) {
    const { data } = await apiClient.get('/predictions', {
      params: {
        patient_id: patientId || undefined,
        predicted_class:
          predictedClass !== '' && predictedClass !== undefined ? predictedClass : undefined,
        min_class: minClass !== '' && minClass !== undefined ? minClass : undefined,
        review_status: reviewStatus || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        page_size: pageSize,
      },
    });
    return data;
  },

  async getDashboardSummary({ activityDays = 30 } = {}) {
    const { data } = await apiClient.get('/predictions/dashboard/summary', {
      params: {
        activity_days: activityDays,
        tz_offset_minutes: getLocalTzOffsetMinutes(),
      },
    });
    return data;
  },

  async getById(predictionId) {
    const { data } = await apiClient.get(`/predictions/${predictionId}`);
    return data;
  },

  async submitReview(predictionId, payload) {
    const { data } = await apiClient.post(`/predictions/${predictionId}/review`, payload);
    return data;
  },

  async getEvaluationMetrics() {
    const { data } = await apiClient.get('/predictions/evaluation');
    return data;
  },
};
