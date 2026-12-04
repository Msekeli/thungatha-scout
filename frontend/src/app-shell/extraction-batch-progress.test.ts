import { strict as assert } from "node:assert";
import { extractionBatchProgressPercent } from "./extraction-batch-progress.ts";

assert.equal(extractionBatchProgressPercent(0, 4), 0);
assert.equal(extractionBatchProgressPercent(1, 4), 25);
assert.equal(extractionBatchProgressPercent(3, 4), 75);
assert.equal(extractionBatchProgressPercent(4, 4), 100);
assert.equal(extractionBatchProgressPercent(5, 4), 100);
assert.equal(extractionBatchProgressPercent(-1, 4), 0);
assert.equal(extractionBatchProgressPercent(1, 0), 0);
