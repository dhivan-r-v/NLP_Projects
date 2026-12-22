const wholeRupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const exactRupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const numbers = new Intl.NumberFormat("en-IN");

export const formatPrice = (value) => (Number.isInteger(value) ? wholeRupees : exactRupees).format(value);
export const formatNumber = (value) => numbers.format(value);

export function formatRating({ rating, rating_count: count }) {
  if (rating === null) return null;
  const stars = `${rating.toFixed(1)} out of 5`;
  return count === null ? stars : `${stars} (${formatNumber(count)})`;
}
