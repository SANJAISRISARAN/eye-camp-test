import apiClient from './apiClient';
import { getLocalTzOffsetMinutes } from '../constants/appointments';

export const appointmentService = {
  async list({
    search = '',
    status = '',
    patientId = '',
    doctorId = '',
    dateFrom = '',
    dateTo = '',
    page = 1,
    pageSize = 50,
  } = {}) {
    const params = {
      page,
      page_size: pageSize,
      tz_offset_minutes: getLocalTzOffsetMinutes(),
    };
    if (search) params.search = search;
    if (status) params.status = status;
    if (patientId) params.patient_id = patientId;
    if (doctorId) params.doctor_id = doctorId;
    if (dateFrom) params.date_from = new Date(`${dateFrom}T00:00:00`).toISOString();
    if (dateTo) params.date_to = new Date(`${dateTo}T23:59:59.999`).toISOString();

    const { data } = await apiClient.get('/appointments', { params });
    return data;
  },

  async getStats() {
    const { data } = await apiClient.get('/appointments/stats/summary', {
      params: { tz_offset_minutes: getLocalTzOffsetMinutes() },
    });
    return data;
  },

  async getById(appointmentId) {
    const { data } = await apiClient.get(`/appointments/${appointmentId}`, {
      params: { tz_offset_minutes: getLocalTzOffsetMinutes() },
    });
    return data;
  },

  async listByPatient(patientId) {
    const { data } = await apiClient.get(`/patients/${patientId}/appointments`, {
      params: { tz_offset_minutes: getLocalTzOffsetMinutes() },
    });
    return data;
  },

  async create(payload) {
    const { data } = await apiClient.post('/appointments', payload);
    return data;
  },

  async update(appointmentId, payload) {
    const { data } = await apiClient.patch(`/appointments/${appointmentId}`, payload, {
      params: { tz_offset_minutes: getLocalTzOffsetMinutes() },
    });
    return data;
  },

  async remove(appointmentId) {
    const { data } = await apiClient.delete(`/appointments/${appointmentId}`);
    return data;
  },
};
