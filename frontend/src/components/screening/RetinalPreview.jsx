import { useState } from 'react';
import Badge from '../common/Badge';
import { formatFileSize } from '../../utils/formatters';

function getQualityBadge(status) {
  if (status === 'acceptable' || status === 'good') {
    return { label: 'Acceptable', variant: 'green' };
  }
  if (status === 'unsuitable') {
    return { label: 'Unsuitable', variant: 'red' };
  }
  return { label: 'Warning', variant: 'amber' };
}

export default function RetinalPreview({
  src,
  processedSrc = null,
  fileName,
  fileSize,
  quality,
  preprocessing = null,
  large = false,
}) {
  const [view, setView] = useState('compare'); // 'original' | 'processed' | 'compare'
  if (!src) return null;

  const badge = quality ? getQualityBadge(quality.status) : null;
  const hasProcessed = Boolean(processedSrc);
  const effectiveView = hasProcessed ? view : 'original';
  const imgHeight = large ? 'max-h-[440px] min-h-[260px]' : 'max-h-[340px]';

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#64748B]">
        <div className="flex min-w-0 items-center gap-2">
          <span className="truncate font-medium text-[#0F172A]">{fileName || 'Fundus image'}</span>
          {fileSize != null && (
            <span className="shrink-0 tabular-nums text-[#94A3B8]">{formatFileSize(fileSize)}</span>
          )}
        </div>

        {hasProcessed && (
          <div className="inline-flex rounded-md border border-[#E2E8F0] bg-slate-50 p-0.5 text-[11px] font-medium">
            {[
              { id: 'original', label: 'Original' },
              { id: 'processed', label: 'Processed' },
              { id: 'compare', label: 'Side-by-side' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setView(tab.id)}
                className={`rounded px-2 py-0.5 transition-colors ${
                  effectiveView === tab.id
                    ? 'bg-white text-[#0F172A] shadow-subtle'
                    : 'text-[#64748B] hover:text-[#0F172A]'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Viewer Canvas */}
      <div
        className={`grid grid-cols-1 gap-3 ${effectiveView === 'compare' ? 'sm:grid-cols-2' : ''}`}
      >
        {(effectiveView === 'original' || effectiveView === 'compare') && (
          <div className="overflow-hidden rounded-lg border border-[#E2E8F0] bg-[#0B1120]">
            {effectiveView === 'compare' && (
              <div className="border-b border-white/10 px-3 py-1 text-[10px] font-medium uppercase tracking-wider text-slate-300">
                Original Upload
              </div>
            )}
            <img
              src={src}
              alt={fileName || 'Original retinal fundus'}
              className={`mx-auto w-full object-contain ${imgHeight}`}
            />
          </div>
        )}

        {(effectiveView === 'processed' || effectiveView === 'compare') && hasProcessed && (
          <div className="overflow-hidden rounded-lg border border-blue-200 bg-[#0B1120]">
            {effectiveView === 'compare' && (
              <div className="border-b border-white/10 px-3 py-1 text-[10px] font-medium uppercase tracking-wider text-blue-200">
                Model Input Preview
              </div>
            )}
            <img
              src={processedSrc}
              alt="Processed retinal fundus input"
              className={`mx-auto w-full object-contain ${imgHeight}`}
            />
          </div>
        )}
      </div>

      {/* Compact Quality Strip */}
      {quality && badge && (
        <div className="rounded-lg border border-[#E2E8F0] bg-slate-50/70 px-3.5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="font-medium text-[#475569]">Image Quality</span>
              <Badge variant={badge.variant}>{badge.label}</Badge>
            </div>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] tabular-nums text-[#64748B]">
              <span>
                Brightness <strong className="text-[#0F172A]">{quality.mean_brightness}</strong>
              </span>
              <span>
                Contrast <strong className="text-[#0F172A]">{quality.contrast_std}</strong>
              </span>
              {quality.sharpness_score != null && (
                <span>
                  Sharpness <strong className="text-[#0F172A]">{quality.sharpness_score}</strong>
                </span>
              )}
              {quality.fov_coverage_pct != null && (
                <span>
                  FOV <strong className="text-[#0F172A]">{quality.fov_coverage_pct}%</strong>
                </span>
              )}
            </div>
          </div>

          {quality.notes?.length > 0 && (
            <ul
              className={`mt-2 list-disc space-y-0.5 border-t border-[#E2E8F0] pl-4 pt-2 text-[11px] ${
                quality.status === 'unsuitable' ? 'text-[#DC2626]' : 'text-[#b45309]'
              }`}
            >
              {quality.notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          )}

          {preprocessing && (
            <p className="mt-1.5 text-[11px] text-[#64748B]">
              Crop: {preprocessing.crop_applied ? 'applied' : 'off'} · CLAHE:{' '}
              {preprocessing.clahe_applied ? `on (${preprocessing.clahe_clip_limit})` : 'off'} ·{' '}
              {preprocessing.preprocessing_time_ms} ms
            </p>
          )}
        </div>
      )}
    </div>
  );
}
