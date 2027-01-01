import { COAT, LAWN, SUIT, type Cast } from './crowd';
/** Who comes to watch in each place, out of a hundred, and in which colours. */
export const CAST: Record<string, Cast> = {
  lahore: [['m15', 24, SUIT], ['f06', 17, LAWN], ['m14', 11, COAT], ['m08', 12, [0x8fa9c4, 0xd9d4c6, 0x5a6b58, 0x7d2f33, 0x3a4a66, 0xa88f5c]], ['m05', 9, [0x7a6a4e, 0x3c4438, 0x59504a, 0x2f3742]], ['m07', 8, [0x4a4238, 0x2f3a46, 0x3b3b3b, 0x5d4c38]], ['m17', 7], ['m02', 8, COAT], ['f09', 6, LAWN]],
  newyork: [['m04', 12], ['m12', 12], ['m18', 12, COAT], ['m10', 11, COAT], ['f14', 11, COAT], ['f07', 11, COAT], ['f08', 10, [0xb9b9b4, 0x2e3440, 0x8a2f3a, 0x3f6a72]], ['m07', 8, [0x2e333a, 0x4a4238, 0x3a3f4a]], ['m17', 7], ['m05', 6, [0x4a4a42, 0x6a5a42]]],
  wild: [['m04', 11], ['m05', 14, [0x8a7a52, 0x4b5f4a, 0x5d4a3a]], ['m18', 14, COAT], ['m10', 12, COAT], ['f07', 14, COAT], ['f14', 14, COAT], ['m07', 10, COAT], ['m12', 11]],
  sand: [['m15', 26, SUIT], ['f06', 16, LAWN], ['m05', 14, [0xb09a6a, 0x8a7a52, 0x5d4a3a]], ['m14', 12, COAT], ['m08', 12, [0xd9d4c6, 0xb7a98c, 0x8fa9c4]], ['f09', 10, LAWN], ['m07', 10, COAT]],
  shore: [['f08', 20, [0xf0e6d6, 0xe0705a, 0x3f8f9a, 0xe3b04a]], ['m08', 18, [0xf0ece0, 0x8fc0c9, 0xe09a7a, 0x9ab87a]], ['m14', 14, [0xe8dcc0, 0xc96a4a, 0x5a9a9a]], ['m02', 12, [0xefe7d8, 0x86a7b5, 0xd6a36a]], ['m12', 12], ['f14', 12, [0xefe7d8, 0xd98a8a, 0x8fb7b0]], ['m17', 12]],
  works: [['m04', 14], ['m05', 18, [0x4a4a42, 0x6a5a42, 0x3c4438]], ['m07', 16, [0x2e333a, 0x4a4238, 0x3a3f4a]], ['m12', 14], ['m18', 12, COAT], ['m10', 12, COAT], ['f07', 14, COAT]],
  guests: [['m18', 16, COAT], ['m10', 14, COAT], ['f14', 18, COAT], ['f07', 16, COAT], ['m02', 12, [0x2c3040, 0x4a4450, 0x6a6a72]], ['m12', 12], ['f08', 12, [0xb9b9b4, 0x8a2f3a, 0x3f6a72]]],
  pit: [['m04', 15], ['m12', 15], ['m05', 12, [0x4a4a42, 0x2c2c30, 0x6a2a22]], ['m07', 12, [0x2e333a, 0x1e1e24, 0x3a3f4a]], ['m10', 10, COAT], ['f14', 12, [0x8a2f3a, 0x22242c, 0xb9b9b4]], ['f08', 12, [0xb9b9b4, 0x2e3440, 0x8a2f3a]], ['m17', 12]],
  court: [['m15', 20, SUIT], ['f06', 20, LAWN], ['f09', 14, LAWN], ['m14', 12, COAT], ['m18', 12, COAT], ['f14', 12, [0xefe7d8, 0xd98a8a, 0x8fb7b0]], ['m02', 10, COAT]],
  tropic: [['m05', 18, [0x8a7a52, 0x4b5f4a, 0x5d4a3a]], ['m08', 18, [0xd9d4c6, 0x8fa9c4, 0x9ab87a]], ['m14', 16, [0xe8dcc0, 0x5a9a9a, 0x8a7a52]], ['f08', 18, [0xf0e6d6, 0xe0705a, 0x3f8f9a]], ['m12', 16], ['f07', 14, [0x4b5f4a, 0x8a7a52, 0xb0a888]]],
};
/** The files that cast needs. */
export const CASTS: Record<string, string[]> = Object.fromEntries(Object.entries(CAST).map(([k, c]) => [k, ['folk_moves', ...c.map(x => 'folk_' + x[0])]]));
/** Everything the Lahore roof is made of, besides what other places use too. */
export const OLD_CITY = [...['concrete', 'tiles', 'planks', 'shutter', 'road'].flatMap(n => [n, n + '_n', n + '_orm']), 'grime', 'windows', 'windows_e', 'signs', 'city', 'city_e', 'kit_street', 'pano_lahore', 'sky_lahore', ...CASTS.lahore];
