declare const __STAMPS__: Record<string, string>;
/** Address of a file in public/, with a mark that changes when its contents change. A browser may keep old files for a while; this way a new version of the game never mixes with them, and files that did not change are not downloaded again. */
export const file = (path: string) => { const s = typeof __STAMPS__ === 'undefined' ? '' : __STAMPS__[path]; return import.meta.env.BASE_URL + path + (s ? '?v=' + s : ''); };
