// The lookup and plans come only from the trusted library reader, never from a chosen file.
// Day and slot are one-based indices into the program, after the app resolves the date.
export function activeDay(day, fourthDay) {
  return typeof fourthDay === 'boolean' && day?.sessionType !== 'Rest' &&
    Number.isInteger(day?.templateDay) && (day.templateDay !== 6 || fourthDay);
}

export function slotFilms({lookup, setups, plans}, {day, slot, fourthDay, movementId, equipment}) {
  if (!Number.isInteger(day) || day < 1 || !Number.isInteger(slot) || slot < 1 ||
      !setups.includes(equipment) || typeof movementId !== 'string') return [];
  const row = lookup.days[day - 1];
  if (!activeDay(row, fourthDay) || row.exercises[slot - 1] !== movementId ||
      !Object.hasOwn(lookup.movements, movementId)) return [];
  const [name, weight] = lookup.movements[movementId][equipment] ?? [];
  if (!name || !weight) return [];
  return plans.filter(({film}) => {
    const b = film.binding;
    return b.movementId === movementId && b.equipment === equipment &&
      b.displayName === name && b.weightMode === weight && b.mapping === 'candidate' &&
      b.variation_id === film.request.variation_id && film.status === 'TECHNICAL_PREVIEW' &&
      film.public_ready === false;
  });
}

export function exactFilm(library, selection, filmId) {
  const matches = slotFilms(library, selection).filter(p => p.film.film_id === filmId);
  if (matches.length !== 1) throw Error('No exact film for this exercise and equipment.');
  return matches[0];
}

export function availableDays(library, equipment, fourthDay) {
  const result = [];
  library.lookup.days.forEach((entry, index) => {
    const day = index + 1;
    if (entry.exercises.some((movementId, i) => slotFilms(library,
      {day, slot:i + 1, fourthDay, movementId, equipment}).length)) result.push(day);
  });
  return result;
}
