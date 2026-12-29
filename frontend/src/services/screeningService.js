import apiClient from './apiClient';

export const screeningService = {
  async previewPredict(file, { enableCrop = false, enableClahe = false } = {}) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('enable_crop', String(Boolean(enableCrop)));
    formData.append('enable_clahe', String(Boolean(enableClahe)));
    const { data } = await apiClient.post('/screening/preview-predict', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async analyze({
    file,
    patientId,
    eyeSide = 'unknown',
    notes = '',
    enableCrop = false,
    enableClahe = false,
  }) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('patient_id', patientId);
    formData.append('eye_side', eyeSide);
    formData.append('enable_crop', String(Boolean(enableCrop)));
    formData.append('enable_clahe', String(Boolean(enableClahe)));
    if (notes) formData.append('notes', notes);

    const { data } = await apiClient.post('/screening/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async createBilateralSession({ patientId, notes = '' }) {
    const { data } = await apiClient.post('/screening/sessions', {
      patient_id: patientId,
      notes: notes || null,
    });
    return data;
  },

  async analyzeEye({
    screeningId,
    eyeSide, // 'OD' or 'OS'
    file,
    enableCrop = false,
    enableClahe = false,
  }) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('enable_crop', String(Boolean(enableCrop)));
    formData.append('enable_clahe', String(Boolean(enableClahe)));

    const segment = eyeSide === 'OD' ? 'right-eye' : 'left-eye';
    const { data } = await apiClient.post(`/screening/${screeningId}/${segment}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  async getBilateralResults(screeningId) {
    const { data } = await apiClient.get(`/screening/${screeningId}/bilateral-results`);
    return data;
  },

  async getHealth() {
    const { data } = await apiClient.get('/health');
    return data;
  },
};
