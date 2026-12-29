import { useEffect, useState } from 'react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../../contexts/ToastContext';
import { authService } from '../../services/authService';
import { extractApiError } from '../../utils/validators';

export default function SettingsPage() {
  const { profile, role, refreshProfile } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState('');
  const [specialization, setSpecialization] = useState('');
  const [licenseNumber, setLicenseNumber] = useState('');
  const [clinicName, setClinicName] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    setFullName(profile?.full_name || '');
    setSpecialization(profile?.specialization || '');
    setLicenseNumber(profile?.license_number || '');
    setClinicName(profile?.clinic_name || '');
  }, [profile]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await authService.updateMyProfile({
        full_name: fullName.trim() || undefined,
        specialization: specialization.trim() || null,
        license_number: licenseNumber.trim() || null,
        clinic_name: clinicName.trim() || null,
      });
      await refreshProfile();
      showToast('Settings saved successfully.');
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <PageContainer
      title="Settings"
      description="Manage your clinician profile, professional details, and clinic information."
    >
      <form onSubmit={handleSubmit} className="max-w-3xl space-y-5">
        {error && <Alert variant="error">{error}</Alert>}

        {/* 1. Clinician Profile */}
        <Card title="1. Clinician Profile" subtitle="Account identity and access role">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="clinical-label" htmlFor="set_name">
                Full Name
              </label>
              <input
                id="set_name"
                className="clinical-input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Dr. Full Name"
              />
            </div>
            <div>
              <label className="clinical-label" htmlFor="set_email">
                Email Address
              </label>
              <input
                id="set_email"
                className="clinical-input"
                value={profile?.email || ''}
                disabled
              />
            </div>
            <div>
              <label className="clinical-label" htmlFor="set_role">
                Role
              </label>
              <input
                id="set_role"
                className="clinical-input capitalize"
                value={role}
                disabled
              />
            </div>
          </div>
        </Card>

        {/* 2. Professional Information */}
        <Card
          title="2. Professional Information"
          subtitle="Credentials displayed on screening reviews and PDF reports"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="clinical-label" htmlFor="set_spec">
                Specialization
              </label>
              <input
                id="set_spec"
                className="clinical-input"
                value={specialization}
                onChange={(e) => setSpecialization(e.target.value)}
                placeholder="e.g. Retina Specialist"
              />
            </div>
            <div>
              <label className="clinical-label" htmlFor="set_license">
                Medical License Number
              </label>
              <input
                id="set_license"
                className="clinical-input"
                value={licenseNumber}
                onChange={(e) => setLicenseNumber(e.target.value)}
                placeholder="License / Registration ID"
              />
            </div>
          </div>
        </Card>

        {/* 3. Clinic / Hospital Information */}
        <Card
          title="3. Clinic / Hospital Information"
          subtitle="Organization associated with your screening practice"
        >
          <div>
            <label className="clinical-label" htmlFor="set_clinic">
              Clinic or Hospital Name
            </label>
            <input
              id="set_clinic"
              className="clinical-input"
              value={clinicName}
              onChange={(e) => setClinicName(e.target.value)}
              placeholder="Ophthalmology Department / Clinic Name"
            />
          </div>

          <div className="mt-4 flex justify-end border-t border-[#E2E8F0] pt-4">
            <Button type="submit" loading={saving}>
              Save Changes
            </Button>
          </div>
        </Card>
      </form>
    </PageContainer>
  );
}
