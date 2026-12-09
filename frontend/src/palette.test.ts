import { test, expect } from 'vitest';
const TOKENS:Record<string,string>={'teal-50':'#F1F8F7','teal-100':'#E3F0EE','teal-200':'#CFE5E2','teal-300':'#B1D4D0','teal-700':'#2F6B66','brown-900':'#3A241E','brown-800':'#52352D','brown-600':'#7A5648','pink-50':'#FEF3F5','pink-100':'#FCE8EC','pink-300':'#F9D1D9','pink-700':'#9C3F55','olive-100':'#E8ECD9','olive-500':'#838F58','olive-700':'#5E6A3A','ochre-700':'#7F5614'};
const PAIRS:[string,string][]=[['brown-900','teal-100'],['brown-800','teal-50'],['brown-600','teal-50'],['teal-700','teal-100'],['pink-700','pink-100'],['olive-700','olive-100'],['ochre-700','pink-100'],['pink-50','pink-700']];
function luminance(hex:string){const rgb=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]}
test('used text and background colors meet WCAG AA',()=>{for(const [fg,bg] of PAIRS){const [light,dark]=[luminance(TOKENS[fg]),luminance(TOKENS[bg])].sort((a,b)=>b-a);expect((light+.05)/(dark+.05),`${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5)}});

