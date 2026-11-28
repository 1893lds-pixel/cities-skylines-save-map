# Highway continuity / 高速主线核查

## Evidence before naming

1. Read native edges, nodes, directed car lanes, curve tangents, lane capacity and original custom route anchors. Do not infer highways purely from current display names, district membership or section length.
2. Trace native directed connectivity through interchanges. Prefer continuing lane capacity and smooth tangents, but do not assume the straightest branch must be the route: a mainline may turn while another highway goes straight.
3. Compare the opposite carriageway using overlapping geometry, opposite travel direction and upstream/downstream connections. A shared intersection in 2D is not a native connection; stacked roads must remain separate.
4. Establish a full corridor from meaningful endpoints and intermediate anchors, then assign both directions one name and number. Use route anchors and a narrow geometric corridor when a shortest-path search would shortcut onto another highway.
5. Audit branch routes, bridge sections and isolated short edges. Bridges normally keep their own landmark identity while the road name remains the parent highway. Genuine airport/port branches may receive separate S-style numbers if the setting calls for them; ramps inherit parent numbers instead of becoming new highways.

## Avoid demonstrated failure modes

- A native aggregate may contain a mainline, entrance/exit ramps and auxiliary lanes. Rebuild map-only name groups by edge IDs when needed. Save original aggregate IDs for future native operations.
- Joining every pair at a shared node merges interchanges. Conversely, preserving every old aggregate name fragments one highway into many roads.
- Nearest parallel geometry alone can pair unrelated ramps; combine overlap ratio, direction and topology. Crossings, loops, terminals and merges need explicit review.
- Distance-only pathfinding can cross another highway to take a shorter route. Do not use that shortcut as evidence that the two named highways are one corridor.
- Count CarLane only when it is an EdgeLane and not MasterLane/PublicOnly/Forbidden/Runway/SideConnection. Counts in older snapshots may include duplicate lane records: use them as corroborating relative capacity until their exact semantics are established.
- Do not rename a collision with suffixes like “高速街/高速巷”. Keep the shared corridor name where appropriate; give distinct routes a deliberate different name/number.

## Verification record

Record paired directed edge-ID paths, direction lengths, overlap/proximity coverage, native node continuity, branch rationale and final canonical names. Verify each paired mainline edge has the canonical name, every edge has exactly one display group, and direction/length/speed/turn constraints are unchanged. Numeric proximity thresholds are diagnostic parameters, not universal rules; adapt to lane separation, scale, elevation and interchanges.

For a corrected corridor, merge all mainline aliases in map labels, search, route legs and driving prompts. A bridge name remains searchable as a landmark. No repair of game connectivity is implied by a naming-only operation.
