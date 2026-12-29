import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Download, FilePlus2 } from 'lucide-react';
import Card from '../../components/common/Card';
import Button from '../../components/common/Button';
import Alert from '../../components/common/Alert';
import { DRGradeBadge } from '../../components/common/Badge';
import Spinner from '../../components/common/Spinner';
import RetinalPreview from '../../components/screening/RetinalPreview';
import ProbabilityChart from '../../components/screening/ProbabilityChart';
import ReviewPanel from '../../components/screening/ReviewPanel';
import { predictionService } from '../../services/predictionService';
import { reportService } from '../../services/reportService';
import { extractApiError } from '../../utils/validators';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function ReportDetailPage() {
  const { predictionId } = useParams();
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [pdfBusy, setPdfBusy] = useState(false);
  const [pdfSuccess, setPdfSuccess] = useState(null);

  const loadRecord = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await predictionService.getById(predictionId);
      setRecord(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [predictionId]);

  useEffect(() => {
    loadRecord();
  }, [loadRecord]);

  const handleSaveReview = async (predId, payload) => {
    await predictionService.submitReview(predId, payload);
    await loadRecord();
  };

  const handleDownloadPdf = async () => {
    setPdfBusy(true);
    setError(null);
    try {
      const blob = await reportService.downloadPredictionPdf(predictionId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `RetinaScreen_${predictionId.slice(0, 8)}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setPdfBusy(false);
    }
  };

  const handleGenerateAndStore = async () => {
    setPdfBusy(true);
    setError(null);
    setPdfSuccess(null);
    try {
      const rep = await reportService.generate({ predictionId, includeProbabilities: true });
      setPdfSuccess(`Stored PDF report ${rep.report_number} in Supabase Storage.`);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setPdfBusy(false);
    }
  };

  if (loading) return <Spinner label="Loading screening record..." />;
  if (error && !record) return <Alert variant="error">{error}</Alert>;
  if (!record) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to="/screening-history"
            className="mb-1 inline-flex items-center gap-1 text-xs font-semibold text-clinical-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Screening History
          </Link>
          <h1 className="text-xl font-bold text-slate-900">
            Screening Review — {record.patient?.full_name || 'Patient'}
          </h1>
          <p className="text-xs text-slate-500">
            MRN: {record.patient?.medical_record_number || '—'} · Analyzed{' '}
            {formatDateTime(record.created_at)}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" loading={pdfBusy} onClick={handleDownloadPdf}>
            <Download className="h-4 w-4" aria-hidden="true" />
            Download PDF
          </Button>
          <Button loading={pdfBusy} onClick={handleGenerateAndStore}>
            <FilePlus2 className="h-4 w-4" aria-hidden="true" />
            Save PDF Report
          </Button>
        </div>
      </div>

      {error && <Alert variant="error">{error}</Alert>}
      {pdfSuccess && <Alert variant="success">{pdfSuccess}</Alert>}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <Card title="Retinal Fundus Photograph">
            {record.signed_image_url ? (
              <RetinalPreview
                src={record.signed_image_url}
                fileName={record.retinal_image?.original_filename}
                fileSize={record.retinal_image?.file_size_bytes}
                quality={record.retinal_image?.quality_metrics}
              />
            ) : (
              <p className="py-12 text-center text-xs text-slate-500">
                Signed image URL unavailable.
              </p>
            )}
          </Card>
        </div>

        <div className="space-y-6 lg:col-span-7">
          <Card
            title="AI Prediction Summary"
            subtitle={`Model: ${record.model_version}`}
            action={<DRGradeBadge grade={record.predicted_class} />}
          >
            <p className="mb-3 text-sm text-slate-700">
              Confidence: <strong>{formatPercent(record.confidence, 2)}</strong>
            </p>
            <ProbabilityChart
              probabilitiesMap={record.probabilities}
              predictedClass={record.predicted_class}
            />
          </Card>

          <ReviewPanel
            predictionId={record.id}
            aiClass={record.predicted_class}
            existingReview={record.clinical_review}
            onSave={handleSaveReview}
          />
        </div>
      </div>
    </div>
  );
}
