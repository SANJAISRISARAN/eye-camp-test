import apiClient from './apiClient';

export const adminService = {
  async listUsers({ page = 1, pageSize = 25 } = {}) {
    const { data } = await apiClient.get('/auth/admin/users', {
      params: { page, page_size: pageSize },
    });
    return data;
  },

  async updateUserRole(userId, payload) {
    const { data } = await apiClient.patch(`/auth/admin/users/${userId}/role`, payload);
    return data;
  },

  async getStats() {
    const { data } = await apiClient.get('/auth/admin/stats');
    return data;
  },

  async getActivity(limit = 30) {
    const { data } = await apiClient.get('/auth/admin/activity', {
      params: { limit },
    });
    return data;
  },
};
