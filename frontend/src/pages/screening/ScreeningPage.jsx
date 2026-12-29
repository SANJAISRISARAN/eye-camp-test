import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { RotateCcw, ScanEye, SlidersHorizontal } from 'lucide-react';
import PageContainer from '../../components/common/PageContainer';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import EyeScreeningPanel from '../../components/screening/EyeScreeningPanel';
import BilateralSummaryCard from '../../components/screening/BilateralSummaryCard';
import { patientService } from '../../services/patientService';
import { screeningService } from '../../services/screeningService';
import { useToast } from '../../contexts/ToastContext';
import { extractApiError, validateFundusImageFile } from '../../utils/validators';

export default function ScreeningPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();

  const [patients, setPatients] = useState([]);
  const [patientId, setPatientId] = useState(searchParams.get('patientId') || '');
  const [notes, setNotes] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const sessionIdRef = useRef(null);

  const [showOptions, setShowOptions] = useState(false);
  const [enableCrop, setEnableCrop] = useState(false);
  const [enableClahe, setEnableClahe] = useState(false);
  const [globalError, setGlobalError] = useState(null);

  // Right Eye (OD) state
  const [odFile, setOdFile] = useState(null);
  const [odPreview, setOdPreview] = useState('');
  const [odResult, setOdResult] = useState(null);
  const [odLoading, setOdLoading] = useState(false);
  const [odError, setOdError] = useState(null);

  // Left Eye (OS) state
  const [osFile, setOsFile] = useState(null);
  const [osPreview, setOsPreview] = useState('');
  const [osResult, setOsResult] = useState(null);
  const [osLoading, setOsLoading] = useState(false);
  const [osError, setOsError] = useState(null);

  useEffect(() => {
    patientService
      .list({ page: 1, pageSize: 100 })
      .then((res) => setPatients(res.items || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (odPreview) URL.revokeObjectURL(odPreview);
    };
  }, [odPreview]);

  useEffect(() => {
    return () => {
      if (osPreview) URL.revokeObjectURL(osPreview);
    };
  }, [osPreview]);

  // Reset bilateral session when switching patients
  const handlePatientChange = (nextPatientId) => {
    setPatientId(nextPatientId);
    setSessionId(null);
    sessionIdRef.current = null;
    setOdResult(null);
    setOsResult(null);
    setOdError(null);
    setOsError(null);
  };

  const handleSelectEye = (side, selected) => {
    const err = validateFundusImageFile(selected);
    if (err) {
      if (side === 'OD') setOdError(err);
      else setOsError(err);
      return;
    }
    setGlobalError(null);
    const nextUrl = URL.createObjectURL(selected);
    if (side === 'OD') {
      if (odPreview) URL.revokeObjectURL(odPreview);
      setOdFile(selected);
      setOdPreview(nextUrl);
      setOdResult(null);
      setOdError(null);
    } else {
      if (osPreview) URL.revokeObjectURL(osPreview);
      setOsFile(selected);
      setOsPreview(nextUrl);
      setOsResult(null);
      setOsError(null);
    }
  };

  const handleRemoveEye = (side) => {
    if (side === 'OD') {
      if (odPreview) URL.revokeObjectURL(odPreview);
      setOdFile(null);
      setOdPreview('');
      setOdResult(null);
      setOdError(null);
    } else {
      if (osPreview) URL.revokeObjectURL(osPreview);
      setOsFile(null);
      setOsPreview('');
      setOsResult(null);
      setOsError(null);
    }
  };

  const handleResetSession = () => {
    handleRemoveEye('OD');
    handleRemoveEye('OS');
    setSessionId(null);
    sessionIdRef.current = null;
    setNotes('');
    setGlobalError(null);
  };

  const ensureSession = async () => {
    if (sessionIdRef.current) return sessionIdRef.current;
    const created = await screeningService.createBilateralSession({
      patientId,
      notes: notes.trim(),
    });
    sessionIdRef.current = created.id;
    setSessionId(created.id);
    return created.id;
  };

  const analyzeSingleEye = async (side) => {
    const file = side === 'OD' ? odFile : osFile;
    if (!file) {
      const msg = `Upload a ${side === 'OD' ? 'Right Eye (OD)' : 'Left Eye (OS)'} image first.`;
      if (side === 'OD') setOdError(msg);
      else setOsError(msg);
      return;
    }

    if (side === 'OD') {
      if (odLoading) return;
      setOdLoading(true);
      setOdError(null);
    } else {
      if (osLoading) return;
      setOsLoading(true);
      setOsError(null);
    }
    setGlobalError(null);

    try {
      let data;
      if (patientId) {
        const sid = await ensureSession();
        data = await screeningService.analyzeEye({
          screeningId: sid,
          eyeSide: side,
          file,
          enableCrop,
          enableClahe,
        });
        showToast(
          `${side === 'OD' ? 'Right Eye (OD)' : 'Left Eye (OS)'} analyzed and saved.`
        );
      } else {
        data = await screeningService.previewPredict(file, {
          enableCrop,
          enableClahe,
        });
        showToast(
          `${side === 'OD' ? 'Right Eye (OD)' : 'Left Eye (OS)'} preview completed.`
        );
      }

      if (side === 'OD') setOdResult(data);
      else setOsResult(data);
    } catch (err) {
      const msg = extractApiError(err);
      if (side === 'OD') setOdError(msg);
      else setOsError(msg);
    } finally {
      if (side === 'OD') setOdLoading(false);
      else setOsLoading(false);
    }
  };

  const handleAnalyzeBoth = async () => {
    if (!odFile && !osFile) {
      setGlobalError('Upload at least one retinal fundus image (Right Eye OD or Left Eye OS).');
      return;
    }
    setGlobalError(null);
    if (odFile) await analyzeSingleEye('OD');
    if (osFile) await analyzeSingleEye('OS');
  };

  const anyLoading = odLoading || osLoading;
  const bothSelected = Boolean(odFile && osFile);

  return (
    <PageContainer
      title="Bilateral AI Screening"
      description="Screen Right Eye (OD) and Left Eye (OS) independently using ResNet50."
      actions={
        <>
          {(odFile || osFile || sessionId) && (
            <Button variant="secondary" size="sm" disabled={anyLoading} onClick={handleResetSession}>
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              New Session
            </Button>
          )}
          <Button
            size="sm"
            loading={anyLoading}
            disabled={anyLoading || (!odFile && !osFile)}
            onClick={handleAnalyzeBoth}
          >
            <ScanEye className="h-4 w-4" aria-hidden="true" />
            {bothSelected ? 'Analyze Both Eyes' : 'Analyze Uploaded Eye'}
          </Button>
        </>
      }
    >
      {globalError && <Alert variant="error">{globalError}</Alert>}

      {/* Compact Session Controls */}
      <Card bodyClass="p-3.5">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12 md:items-end">
          <div className="md:col-span-5">
            <label className="clinical-label" htmlFor="bs_patient">
              Patient Record (optional for quick preview)
            </label>
            <select
              id="bs_patient"
              className="clinical-input"
              value={patientId}
              disabled={anyLoading}
              onChange={(e) => handlePatientChange(e.target.value)}
            >
              <option value="">Quick preview (no patient selected)</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.medical_record_number} — {p.full_name}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-5">
            <label className="clinical-label" htmlFor="bs_notes">
              Session Notes (Optional)
            </label>
            <input
              id="bs_notes"
              className="clinical-input"
              value={notes}
              disabled={anyLoading}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Dilated bilateral exam"
            />
          </div>

          <div className="md:col-span-2 flex justify-end">
            <button
              type="button"
              onClick={() => setShowOptions((p) => !p)}
              className="inline-flex h-9 items-center gap-1.5 rounded-md border border-[#E2E8F0] bg-white px-3 text-xs font-medium text-[#475569] hover:bg-slate-50"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
              Options
            </button>
          </div>
        </div>

        {showOptions && (
          <div className="mt-3 flex flex-wrap items-center gap-4 border-t border-[#E2E8F0] pt-3 text-xs text-[#475569]">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={enableCrop}
                onChange={(e) => setEnableCrop(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-slate-300 text-[#2563EB]"
              />
              Conservative retinal-region crop
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={enableClahe}
                onChange={(e) => setEnableClahe(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-slate-300 text-[#2563EB]"
              />
              Optional LAB CLAHE enhancement
            </label>
            <span className="text-[11px] text-[#64748B]">
              Original images are stored unmodified.
            </span>
          </div>
        )}
      </Card>

      {/* Two Independent Eye Panels */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <EyeScreeningPanel
          eyeSide="OD"
          title="Right Eye (OD)"
          file={odFile}
          previewUrl={odPreview}
          result={odResult}
          loading={odLoading}
          error={odError}
          disabled={false}
          onSelectFile={(f) => handleSelectEye('OD', f)}
          onRemoveFile={() => handleRemoveEye('OD')}
          onAnalyze={() => analyzeSingleEye('OD')}
        />

        <EyeScreeningPanel
          eyeSide="OS"
          title="Left Eye (OS)"
          file={osFile}
          previewUrl={osPreview}
          result={osResult}
          loading={osLoading}
          error={osError}
          disabled={false}
          onSelectFile={(f) => handleSelectEye('OS', f)}
          onRemoveFile={() => handleRemoveEye('OS')}
          onAnalyze={() => analyzeSingleEye('OS')}
        />
      </div>

      {/* Bilateral Screening Summary */}
      <BilateralSummaryCard
        rightResult={odResult}
        leftResult={osResult}
        sessionId={sessionId}
      />
    </PageContainer>
  );
}
