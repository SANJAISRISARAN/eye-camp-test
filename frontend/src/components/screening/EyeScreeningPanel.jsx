import { Link } from 'react-router-dom';
import { RotateCcw, ScanEye, Trash2 } from 'lucide-react';
import Card from '../common/Card';
import Button from '../common/Button';
import Badge, { DRGradeBadge } from '../common/Badge';
import Alert from '../common/Alert';
import ImageDropzone from './ImageDropzone';
import RetinalPreview from './RetinalPreview';
import ProbabilityChart from './ProbabilityChart';
import { formatDateTime, formatPercent } from '../../utils/formatters';

export default function EyeScreeningPanel({
  eyeSide, // 'OD' | 'OS'
  title, // 'Right Eye (OD)' | 'Left Eye (OS)'
  file,
  previewUrl,
  result,
  loading,
  error,
  disabled,
  onSelectFile,
  onRemoveFile,
  onAnalyze,
}) {
  const isCompleted = result?.screening_status === 'COMPLETED' || Boolean(result?.prediction);
  const predictedClass =
    result?.predicted_class ?? result?.prediction?.predicted_class ?? null;
  const confidence =
    result?.confidence ?? result?.prediction?.confidence ?? null;
  const allClasses =
    result?.all_classes ?? result?.prediction?.all_classes ?? null;
  const quality = result?.quality ?? null;
  const preprocessing = result?.preprocessing ?? null;
  const processedSrc = result?.processed_image_data_url ?? null;
  const timestamp = result?.created_at ?? result?.prediction?.predicted_at ?? null;
  const modelVersion = result?.model_version ?? result?.prediction?.model_version ?? null;
  const predictionId = result?.prediction_id ?? null;

  return (
    <Card
      title={title}
      subtitle={eyeSide === 'OD' ? 'Oculus Dexter · Independent analysis' : 'Oculus Sinister · Independent analysis'}
      action={
        isCompleted ? (
          <Badge variant="green">Completed</Badge>
        ) : loading ? (
          <Badge variant="blue">Analyzing...</Badge>
        ) : error ? (
          <Badge variant="red">Failed</Badge>
        ) : file ? (
          <Badge variant="blue">Image Ready</Badge>
        ) : (
          <Badge variant="neutral">Not Screened</Badge>
        )
      }
    >
      <div className="space-y-4">
        {error && <Alert variant="error">{error}</Alert>}

        {previewUrl ? (
          <div className="space-y-3">
            <RetinalPreview
              src={previewUrl}
              processedSrc={processedSrc}
              fileName={file?.name}
              fileSize={file?.size}
              quality={quality}
              preprocessing={preprocessing}
            />

            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <label className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-md border border-[#E2E8F0] bg-white px-2.5 text-xs font-medium text-[#475569] hover:bg-slate-50">
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                  Replace
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/bmp,image/tiff,image/webp"
                    className="hidden"
                    disabled={loading || disabled}
                    onChange={(e) => {
                      const next = e.target.files?.[0];
                      if (next) onSelectFile(next);
                      e.target.value = '';
                    }}
                  />
                </label>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={loading || disabled}
                  onClick={onRemoveFile}
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Remove
                </Button>
              </div>

              <Button
                size="sm"
                loading={loading}
                disabled={disabled || !file}
                onClick={onAnalyze}
              >
                <ScanEye className="h-3.5 w-3.5" aria-hidden="true" />
                Analyze {eyeSide === 'OD' ? 'Right Eye' : 'Left Eye'}
              </Button>
            </div>
          </div>
        ) : (
          <ImageDropzone
            onFileSelect={onSelectFile}
            disabled={loading || disabled}
            compact
          />
        )}

        {/* Independent Eye Result */}
        {isCompleted && predictedClass !== null && (
          <div className="space-y-3 border-t border-[#E2E8F0] pt-4">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#E2E8F0] bg-slate-50/70 px-3 py-2.5">
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wider text-[#64748B]">
                  {eyeSide} Prediction
                </p>
                <div className="mt-1">
                  <DRGradeBadge grade={predictedClass} />
                </div>
              </div>
              <div className="text-right">
                <p className="text-[10px] font-medium uppercase tracking-wider text-[#64748B]">
                  Confidence
                </p>
                <p className="text-lg font-semibold tabular-nums text-[#0F172A]">
                  {confidence != null ? formatPercent(confidence, 1) : '—'}
                </p>
              </div>
            </div>

            {allClasses && <ProbabilityChart allClasses={allClasses} />}

            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B]">
              <span>
                {timestamp ? formatDateTime(timestamp) : ''}
                {modelVersion ? ` · ${modelVersion}` : ''}
              </span>
              {predictionId && (
                <Link
                  to={`/reports/${predictionId}`}
                  className="font-medium text-[#2563EB] hover:underline"
                >
                  Open Review &amp; PDF
                </Link>
              )}
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
