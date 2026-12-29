import apiClient from './apiClient';

export const patientService = {
  async list({ search = '', page = 1, pageSize = 20 } = {}) {
    const { data } = await apiClient.get('/patients', {
      params: { search: search || undefined, page, page_size: pageSize },
    });
    return data;
  },

  async getById(patientId) {
    const { data } = await apiClient.get(`/patients/${patientId}`);
    return data;
  },

  async create(payload) {
    const { data } = await apiClient.post('/patients', payload);
    return data;
  },

  async update(patientId, payload) {
    const { data } = await apiClient.patch(`/patients/${patientId}`, payload);
    return data;
  },

  async remove(patientId) {
    const { data } = await apiClient.delete(`/patients/${patientId}`);
    return data;
  },
};
