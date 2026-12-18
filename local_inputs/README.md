# Test inputs

The two original generated MP4 test patterns contain frame counters, no audio and no people. Each is 640 × 360 and five seconds long. The 15 FPS clip has 75 frames and the 30 FPS clip has 150. They exercise decoding, sampling and queue processing. Each should yield five samples and zero faces under YuNet. The synthetic UI demo can generate simulated names even when nobody appears.

Upload each separately through Recordings. Queue both to demonstrate job order. For a local, isolated detector test with no database writes, run `python scripts/check_demo_assets.py` from the repository root.

Use new filenames for personal clips. Never replace either tracked fixture with a private recording. Other files in this directory stay ignored. Keep real images, registration data, evidence and exports private.
