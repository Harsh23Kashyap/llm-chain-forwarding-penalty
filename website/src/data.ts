// Loads data.json, which build/project_data.py writes from validated results only.
export interface Claim { id: string; text: string; label: string; display_values: string[]; evidence: string[] }
export interface Order {
  key: string; claim: string; links: string[]; received: string[]; kept: string[];
  forward: string; ensemble: string; random: string; pointer: string;
}
export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: Claim[];
  models: { key: string; name: string }[];
  singles: { key: string; name: string; f1: string }[];
  orders: Order[];
  fixed_order: string;
  means: { avg_single: string; random: string; forward: string; best_single: string };
  n_slice: string;
  primary: { claim: string; estimate: Signed; lo: Signed; hi: Signed; verdict: string; pointer: string };
}
export interface Signed { value: string; sign: number }

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.orders) || data.orders.length === 0) {
    throw new Error("unexpected data shape");
  }
  return data;
}
