import { useState } from 'react';
import Card from '../common/Card';
import Button from '../common/Button';
import Alert from '../common/Alert';
import { DR_CLASSES } from '../../constants/drClasses';

export default function ReviewPanel({ predictionId, aiClass, existingReview, onSave }) {
  const [finalGrade, setFinalGrade] = useState(existingReview?.final_grade ?? aiClass ?? 0);
  const [reviewStatus, setReviewStatus] = useState(
    existingReview?.review_status || 'confirmed'
  );
  const [notes, setNotes] = useState(existingReview?.clinical_notes || '');
  const [followUp, setFollowUp] = useState(existingReview?.follow_up_recommendation || '');
  const [referral, setReferral] = useState(Boolean(existingReview?.referral_required));
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      await onSave(predictionId, {
        final_grade: Number(finalGrade),
        review_status: reviewStatus,
        clinical_notes: notes || null,
        follow_up_recommendation: followUp || null,
        referral_required: referral,
      });
      setMessage('Clinician review saved successfully.');
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Failed to save review.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title="Ophthalmologist Review"
      subtitle="Confirm or override the AI screening grade for the final clinical record"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {message && <Alert variant="success">{message}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="clinical-label" htmlFor="final_grade">
              Final Clinician Grade
            </label>
            <select
              id="final_grade"
              className="clinical-input"
              value={finalGrade}
              onChange={(e) => setFinalGrade(Number(e.target.value))}
            >
              {DR_CLASSES.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.displayLabel}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="clinical-label" htmlFor="review_status">
              Review Status
            </label>
            <select
              id="review_status"
              className="clinical-input"
              value={reviewStatus}
              onChange={(e) => setReviewStatus(e.target.value)}
            >
              <option value="confirmed">Confirmed (Agrees with AI)</option>
              <option value="overridden">Overridden (Clinician Adjusted)</option>
              <option value="inconclusive">Inconclusive (Re-image Needed)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="clinical-label" htmlFor="clinical_notes">
            Clinical Observations
          </label>
          <textarea
            id="clinical_notes"
            rows={3}
            className="clinical-input"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Document microaneurysms, hemorrhages, exudates, macular findings..."
          />
        </div>

        <div>
          <label className="clinical-label" htmlFor="follow_up">
            Follow-Up Recommendation
          </label>
          <input
            id="follow_up"
            className="clinical-input"
            value={followUp}
            onChange={(e) => setFollowUp(e.target.value)}
            placeholder="e.g. Repeat dilated exam in 6 months / urgent OCT"
          />
        </div>

        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={referral}
            onChange={(e) => setReferral(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-clinical-700 focus:ring-clinical-600"
          />
          Specialist retina referral required
        </label>

        <div className="flex justify-end">
          <Button type="submit" loading={saving}>
            Save Clinical Review
          </Button>
        </div>
      </form>
    </Card>
  );
}
