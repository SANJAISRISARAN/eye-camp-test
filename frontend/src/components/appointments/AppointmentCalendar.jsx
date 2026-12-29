import { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import {
  formatTimeOnly,
  getAppointmentStatusMeta,
  toLocalDateKey,
} from '../../constants/appointments';
import AppointmentStatusBadge from './AppointmentStatusBadge';

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

function startOfWeek(date) {
  const d = new Date(date);
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() - d.getDay());
  return d;
}

export default function AppointmentCalendar({ appointments = [], onSelectAppointment }) {
  const [viewMode, setViewMode] = useState('month'); // 'month' | 'week'
  const [cursor, setCursor] = useState(() => {
    const now = new Date();
    now.setHours(0, 0, 0, 0);
    return now;
  });

  const todayKey = toLocalDateKey(new Date());

  const byDate = useMemo(() => {
    const map = {};
    appointments.forEach((appt) => {
      const key = toLocalDateKey(appt.appointment_date);
      if (!key) return;
      if (!map[key]) map[key] = [];
      map[key].push(appt);
    });
    Object.values(map).forEach((list) =>
      list.sort((a, b) => new Date(a.appointment_date) - new Date(b.appointment_date))
    );
    return map;
  }, [appointments]);

  const monthCells = useMemo(() => {
    const year = cursor.getFullYear();
    const month = cursor.getMonth();
    const firstDay = new Date(year, month, 1);
    const startOffset = firstDay.getDay();
    const startDate = new Date(year, month, 1 - startOffset);

    const cells = [];
    for (let i = 0; i < 42; i += 1) {
      const cellDate = new Date(startDate);
      cellDate.setDate(startDate.getDate() + i);
      cells.push({
        date: cellDate,
        key: toLocalDateKey(cellDate),
        inCurrentMonth: cellDate.getMonth() === month,
      });
    }
    return cells;
  }, [cursor]);

  const weekDays = useMemo(() => {
    const start = startOfWeek(cursor);
    return Array.from({ length: 7 }, (_, i) => {
      const d = new Date(start);
      d.setDate(start.getDate() + i);
      return { date: d, key: toLocalDateKey(d) };
    });
  }, [cursor]);

  const step = (direction) => {
    const next = new Date(cursor);
    if (viewMode === 'month') {
      next.setMonth(cursor.getMonth() + direction, 1);
    } else {
      next.setDate(cursor.getDate() + direction * 7);
    }
    setCursor(next);
  };

  const goToday = () => {
    const now = new Date();
    now.setHours(0, 0, 0, 0);
    setCursor(now);
  };

  const headerLabel =
    viewMode === 'month'
      ? cursor.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
      : `${weekDays[0].date.toLocaleDateString(undefined, {
          month: 'short',
          day: 'numeric',
        })} – ${weekDays[6].date.toLocaleDateString(undefined, {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
        })}`;

  return (
    <div className="clinical-card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-3.5">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => step(-1)}
            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
            aria-label={viewMode === 'month' ? 'Previous month' : 'Previous week'}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </button>
          <h2 className="min-w-[160px] text-center text-sm font-semibold text-slate-900">
            {headerLabel}
          </h2>
          <button
            type="button"
            onClick={() => step(1)}
            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
            aria-label={viewMode === 'month' ? 'Next month' : 'Next week'}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={goToday}
            className="ml-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Today
          </button>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setViewMode('month')}
            className={`rounded-md px-3 py-1 transition-colors ${
              viewMode === 'month' ? 'bg-white text-clinical-800 shadow-sm' : 'text-slate-600'
            }`}
          >
            Month
          </button>
          <button
            type="button"
            onClick={() => setViewMode('week')}
            className={`rounded-md px-3 py-1 transition-colors ${
              viewMode === 'week' ? 'bg-white text-clinical-800 shadow-sm' : 'text-slate-600'
            }`}
          >
            Week
          </button>
        </div>
      </div>

      {viewMode === 'month' ? (
        <div className="overflow-x-auto">
          <div className="min-w-[700px]">
            <div className="grid grid-cols-7 border-b border-slate-100 bg-slate-50 text-center text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              {WEEKDAYS.map((day) => (
                <div key={day} className="py-2">
                  {day}
                </div>
              ))}
            </div>
            <div className="grid grid-cols-7 divide-x divide-y divide-slate-100">
              {monthCells.map((cell) => {
                const items = byDate[cell.key] || [];
                const isToday = cell.key === todayKey;
                return (
                  <div
                    key={cell.key}
                    className={`min-h-[104px] p-1.5 ${
                      cell.inCurrentMonth ? 'bg-white' : 'bg-slate-50/60'
                    }`}
                  >
                    <div className="mb-1 flex items-center justify-between px-1">
                      <span
                        className={`inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${
                          isToday
                            ? 'bg-clinical-700 text-white'
                            : cell.inCurrentMonth
                              ? 'text-slate-700'
                              : 'text-slate-400'
                        }`}
                      >
                        {cell.date.getDate()}
                      </span>
                      {items.length > 0 && (
                        <span className="text-[10px] font-semibold text-slate-400">
                          {items.length}
                        </span>
                      )}
                    </div>

                    <div className="space-y-1">
                      {items.slice(0, 3).map((appt) => {
                        const meta = getAppointmentStatusMeta(appt.status);
                        return (
                          <button
                            key={appt.id}
                            type="button"
                            onClick={() => onSelectAppointment(appt)}
                            className={`flex w-full items-center gap-1 rounded border px-1.5 py-0.5 text-left text-[11px] font-medium transition-colors ${meta.calendarPill}`}
                          >
                            {appt.is_overdue && (
                              <span
                                className="h-1.5 w-1.5 shrink-0 rounded-full bg-red-600"
                                title="Overdue"
                              />
                            )}
                            <span className="shrink-0 opacity-80">
                              {formatTimeOnly(appt.appointment_date)}
                            </span>
                            <span className="truncate">
                              {appt.patient?.full_name || appt.reason}
                            </span>
                          </button>
                        );
                      })}
                      {items.length > 3 && (
                        <p className="px-1 text-[10px] font-semibold text-slate-500">
                          +{items.length - 3} more
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {weekDays.map((day) => {
            const items = byDate[day.key] || [];
            const isToday = day.key === todayKey;
            return (
              <div key={day.key} className="grid grid-cols-1 gap-2 p-4 sm:grid-cols-12">
                <div className="sm:col-span-3">
                  <div
                    className={`inline-flex items-center gap-2 text-sm font-semibold ${
                      isToday ? 'text-clinical-700' : 'text-slate-900'
                    }`}
                  >
                    {day.date.toLocaleDateString(undefined, {
                      weekday: 'short',
                      month: 'short',
                      day: 'numeric',
                    })}
                    {isToday && (
                      <span className="rounded-full bg-clinical-100 px-2 py-0.5 text-[10px] font-semibold text-clinical-800">
                        Today
                      </span>
                    )}
                  </div>
                </div>
                <div className="space-y-2 sm:col-span-9">
                  {items.length === 0 ? (
                    <p className="text-xs text-slate-400">No appointments scheduled.</p>
                  ) : (
                    items.map((appt) => (
                      <button
                        key={appt.id}
                        type="button"
                        onClick={() => onSelectAppointment(appt)}
                        className="flex w-full flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-left transition-colors hover:border-clinical-300 hover:bg-clinical-50/40"
                      >
                        <div>
                          <div className="text-sm font-semibold text-slate-900">
                            {formatTimeOnly(appt.appointment_date)} ·{' '}
                            {appt.patient?.full_name || 'Patient'}
                          </div>
                          <div className="text-xs text-slate-500">{appt.reason}</div>
                        </div>
                        <AppointmentStatusBadge
                          status={appt.status}
                          isOverdue={appt.is_overdue}
                          isToday={appt.is_today}
                        />
                      </button>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
