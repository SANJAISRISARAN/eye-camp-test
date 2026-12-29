import { useRef, useState } from 'react';
import { UploadCloud } from 'lucide-react';
import { APP_CONFIG } from '../../constants/config';

export default function ImageDropzone({ onFileSelect, disabled = false, compact = false }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    const file = e.dataTransfer?.files?.[0];
    if (file) onFileSelect(file);
  };

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => !disabled && inputRef.current?.click()}
      onKeyDown={(e) => {
        if (!disabled && (e.key === 'Enter' || e.key === ' ')) inputRef.current?.click();
      }}
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed text-center transition-colors ${
        compact ? 'px-4 py-6' : 'min-h-[340px] px-6 py-12'
      } ${
        dragging
          ? 'border-[#2563EB] bg-blue-50/50'
          : 'border-slate-300 bg-slate-50/60 hover:border-[#2563EB]/60 hover:bg-blue-50/20'
      } ${disabled ? 'cursor-not-allowed opacity-60' : ''}`}
    >
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-md border border-[#E2E8F0] bg-white text-[#2563EB]">
        <UploadCloud className="h-5 w-5" aria-hidden="true" />
      </div>
      <p className="text-[13px] font-medium text-[#0F172A]">
        Drop retinal fundus photograph or <span className="text-[#2563EB]">browse files</span>
      </p>
      <p className="mt-1 text-xs text-[#64748B]">
        JPG, PNG, BMP, TIFF, WebP · Up to {APP_CONFIG.maxUploadSizeMb} MB
      </p>
      <input
        ref={inputRef}
        type="file"
        accept={APP_CONFIG.acceptedImageTypes}
        className="hidden"
        disabled={disabled}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) onFileSelect(file);
        }}
      />
    </div>
  );
}
