# Optional game artwork references

The web viewer uses a pinned [RePoE PoE2 snapshot](https://github.com/repoe-fork/poe2/tree/b8b897d8ec79b2a53ba95b995ae28841c6d99ac4) for factual name-to-art-path mappings. The upstream repository's MIT notice is in `third_party/repoe-LICENSE.txt`. Game data and artwork remain © Grinding Gear Games; this project is not affiliated with or endorsed by GGG.

No game artwork is bundled. When a visitor explicitly enables **Покажи игровите изображения**, the browser requests matching images from [Poe2DB](https://poe2db.tw/)'s image CDN. These requests reveal the image paths and the visitor's IP address to that provider, but send no account name, profile, cookies from this site, or referrer. The opt-in is stored in this browser only and can be turned off. Missing or ambiguous matches fall back to a symbol. For a rare item, a matching base-type image is labelled as such; it is not the unique artwork.

The checked-in catalog contains paths only. To regenerate it, explicitly run `python tools/update_art_catalog.py`. The script reads the pinned GitHub snapshot, not the game client or private accounts. Updating the revision requires reviewing changes and checking sample images. The build does not download artwork. Review GGG's current [terms](https://www.pathofexile.com/legal/terms-of-use-and-privacy-policy) and the image provider's conditions before broader or commercial distribution.

## Hosted reference catalog

Passive icons use the skill-icon paths from the verified, pinned GGG tree
export. The viewer converts valid PNG paths to the matching WebP CDN URL only
when artwork is opted in. It does not bundle game artwork; unavailable icons
are replaced by original schematic symbols.

The PoE2 Navigator Supabase project contains a server-only
`navigator_game_catalog` table with three rows (bases, uniques and gems)
from the same pinned RePoE revision. The rows contain structured reference
metadata and art paths, not image binaries or account profiles. RLS is enabled
and there are no client read policies. The web viewer currently uses its
bundled path catalog; it does not query this table or upload a profile when an
item is selected. The hosted catalog is a separate reference copy, not a
license to redistribute GGG artwork or Mobalytics guide text. See the table
schema migration in `supabase/migrations`.
