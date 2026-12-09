import { useQuery } from '@tanstack/react-query';
export const base=import.meta.env.VITE_API_BASE??'';
export async function get<T>(path:string):Promise<T>{
  // A request that never finishes used to leave the case page looking blank forever.
  const controller=new AbortController();
  const timeout=setTimeout(()=>controller.abort(),20_000);
  try {
    const response=await fetch(base+path,{signal:controller.signal});
    if(!response.ok)throw new Error(`Request failed (${response.status}) for ${path}`);
    return await response.json() as T;
  } catch(error) {
    if(error instanceof DOMException && error.name==='AbortError')throw new Error(`The request for ${path} timed out. Check that the API server is running and try again.`);
    if(error instanceof TypeError)throw new Error(`Could not connect to the API at ${base||'this site'}. Check that the API server is running.`);
    throw error;
  } finally { clearTimeout(timeout); }
}
// Keep pages warm while navigating; the case data is read-only and rarely changes.
export function useApi<T>(path:string,enabled=true){return useQuery({queryKey:[path],queryFn:()=>get<T>(path),enabled,staleTime:60_000,gcTime:5*60_000,retry:1})}
export type Card={case_pk:string;title:string;decision_year:number;bench_size:number;tier:string;scr_citation:string;area:string;subtopic:string;pdf_url:string;snippet:string;cited_by:number;treatment_counts:Record<string,number>};
export type Search={mode:string;results:{case:Card;passages:{text:string;highlights:number[][]}[];why:{channels:string[]}}[];total_estimate:number};
