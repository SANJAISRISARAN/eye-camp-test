import { useEffect, useState } from 'react';
import Modal from '../common/Modal';
import Button from '../common/Button';
import Alert from '../common/Alert';

const INITIAL = {
  medical_record_number: '',
  full_name: '',
  date_of_birth: '',
  sex: 'undisclosed',
  phone: '',
  email: '',
  diabetes_type: '',
  diabetes_duration_years: '',
  notes: '',
};

export default function PatientFormModal({ open, onClose, onSubmit, initialData = null, loading = false }) {
  const [form, setForm] = useState(INITIAL);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (open) {
      setError(null);
      setForm(
        initialData
          ? {
              medical_record_number: initialData.medical_record_number || '',
              full_name: initialData.full_name || '',
              date_of_birth: initialData.date_of_birth || '',
              sex: initialData.sex || 'undisclosed',
              phone: initialData.phone || '',
              email: initialData.email || '',
              diabetes_type: initialData.diabetes_type || '',
              diabetes_duration_years: initialData.diabetes_duration_years ?? '',
              notes: initialData.notes || '',
            }
          : INITIAL
      );
    }
  }, [open, initialData]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    if (!form.full_name.trim() || (!initialData && !form.medical_record_number.trim())) {
      setError('Patient name and medical record number are required.');
      return;
    }
    const payload = {
      ...form,
      date_of_birth: form.date_of_birth || null,
      email: form.email || null,
      phone: form.phone || null,
      diabetes_type: form.diabetes_type || null,
      diabetes_duration_years:
        form.diabetes_duration_years === '' ? null : Number(form.diabetes_duration_years),
      notes: form.notes || null,
    };
    if (initialData) delete payload.medical_record_number;
    const errMsg = await onSubmit(payload);
    if (errMsg) setError(errMsg);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={initialData ? 'Edit Patient Record' : 'Register New Patient'}
      maxWidth="max-w-xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert variant="error">{error}</Alert>}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="clinical-label" htmlFor="mrn">
              Medical Record Number *
            </label>
            <input
              id="mrn"
              name="medical_record_number"
              className="clinical-input"
              value={form.medical_record_number}
              onChange={handleChange}
              disabled={Boolean(initialData)}
              placeholder="e.g. MRN-2026-001"
              required={!initialData}
            />
          </div>
          <div>
            <label className="clinical-label" htmlFor="full_name">
              Full Name *
            </label>
            <input
              id="full_name"
              name="full_name"
              className="clinical-input"
              value={form.full_name}
              onChange={handleChange}
              placeholder="Patient full name"
              required
            />
          </div>
          <div>
            <label className="clinical-label" htmlFor="dob">
              Date of Birth
            </label>
            <input
              id="dob"
              type="date"
              name="date_of_birth"
              className="clinical-input"
              value={form.date_of_birth}
              onChange={handleChange}
            />
          </div>
          <div>
            <label className="clinical-label" htmlFor="sex">
              Sex
            </label>
            <select id="sex" name="sex" className="clinical-input" value={form.sex} onChange={handleChange}>
              <option value="undisclosed">Undisclosed</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div>
            <label className="clinical-label" htmlFor="diabetes_type">
              Diabetes Type
            </label>
            <select
              id="diabetes_type"
              name="diabetes_type"
              className="clinical-input"
              value={form.diabetes_type}
              onChange={handleChange}
            >
              <option value="">Select...</option>
              <option value="Type 1">Type 1</option>
              <option value="Type 2">Type 2</option>
              <option value="Gestational">Gestational</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div>
            <label className="clinical-label" htmlFor="diabetes_duration_years">
              Duration (Years)
            </label>
            <input
              id="diabetes_duration_years"
              type="number"
              min="0"
              max="120"
              step="0.5"
              name="diabetes_duration_years"
              className="clinical-input"
              value={form.diabetes_duration_years}
              onChange={handleChange}
            />
          </div>
          <div>
            <label className="clinical-label" htmlFor="phone">
              Phone
            </label>
            <input
              id="phone"
              name="phone"
              className="clinical-input"
              value={form.phone}
              onChange={handleChange}
            />
          </div>
          <div>
            <label className="clinical-label" htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              name="email"
              className="clinical-input"
              value={form.email}
              onChange={handleChange}
            />
          </div>
        </div>

        <div>
          <label className="clinical-label" htmlFor="notes">
            Clinical Notes
          </label>
          <textarea
            id="notes"
            name="notes"
            rows={3}
            className="clinical-input"
            value={form.notes}
            onChange={handleChange}
            placeholder="Relevant medical or ocular history..."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={loading}>
            {initialData ? 'Save Changes' : 'Register Patient'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
