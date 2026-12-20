const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

const [pilotArg, outputArg, packageArg] = process.argv.slice(2);
if (!pilotArg || !outputArg || !packageArg) {
    console.error("Usage: node f5-capacity.cjs <pilot directory> <new output directory> <f5stegojs package directory>");
    process.exit(2);
}

const pilot = path.resolve(pilotArg);
const output = path.resolve(outputArg);
const packagePath = path.resolve(packageArg);
assert.equal(require(path.join(packagePath, "package.json")).version, "0.1.2");
const F5 = require(packagePath);
const key = Buffer.from("local-dfir-pilot", "utf8");
const rates = ["0.005", "0.010", "0.020"];
const covers = ["camera", "brick", "grass", "gravel"];

function syntheticPayload(length) {
    const digestSize = 32;
    const chunks = [];
    for (let index = 0; index * digestSize < length; index += 1) {
        const chunk = createHash("sha256").update(`dfir-f5-capacity-v1:${index}`).digest();
        chunks.push(chunk);
    }
    return Buffer.concat(chunks).subarray(0, length);
}

function roundTrip(cover, payload) {
    let stego;
    try {
        stego = new F5(key).embed(cover, payload);
    } catch (error) {
        if (String(error).startsWith("capacity exceeded")) {
            return { status: "capacity_exceeded" };
        }
        throw error;
    }
    const recovered = Buffer.from(new F5(key).extract(stego));
    if (!payload.equals(recovered)) {
        return { status: "payload_mismatch" };
    }
    return { status: "exact", stego };
}

function writeCsv(filename, rows) {
    const csv = rows.map((row) => row.join(",")).join("\r\n") + "\r\n";
    fs.writeFileSync(path.join(output, filename), csv);
}

const capacityRows = [[
    "image", "width", "height", "cover_nzAC", "encoder_limit_bytes",
    "max_payload_bytes", "max_payload_bits", "max_bpp", "max_bpnzAC",
    "next_payload_bytes", "next_status",
]];
const rateRows = [["image", "target_bpp", "payload_bytes", "payload_bits", "actual_bpp", "cover_nzAC", "bpnzAC"]];
const attempts = [["image", "payload_bytes", "status"]];
const pilotSizes = rates.map((rate) => fs.statSync(path.join(pilot, `payload-${rate}.bin`)).size);
fs.mkdirSync(output);

for (const image of covers) {
    const coverName = `${image}-q95.jpg`;
    const cover = fs.readFileSync(path.join(pilot, "covers", coverName));
    const parsed = new F5(key);
    parsed.parse(cover);
    const { samplesPerLine: width, scanLines: height, components } = parsed.frame;
    assert.equal(components.length, 1, `${coverName}: expected grayscale JPEG`);
    assert.equal(width, 512);
    assert.equal(height, 512);
    const stats = parsed.analyze();
    const nzAC = stats.coeff_large + stats.coeff_one;
    assert(nzAC > 0, `${coverName}: no nonzero AC coefficients`);

    // In v0.1.2, automatic coding checks the message plus its two-byte
    // length field against these ceilings for payloads shorter than 32768 bytes.
    const encoderLimit = Math.max(...stats.capacity) - 2;
    assert(encoderLimit >= 1 && encoderLimit + 1 < 32768, `${coverName}: unexpected capacity range`);
    const stream = syntheticPayload(encoderLimit + 1);
    let nextStatus;
    let found = false;
    for (let size = encoderLimit + 1; size >= 1; size -= 1) {
        const payload = stream.subarray(0, size);
        const result = roundTrip(cover, payload);
        attempts.push([image, size, result.status]);
        if (size === encoderLimit + 1) {
            assert.equal(result.status, "capacity_exceeded", `${coverName}: encoder limit check failed`);
        }
        if (result.status === "exact") {
            const bits = size * 8;
            fs.writeFileSync(path.join(output, `${image}-max-stego.jpg`), result.stego);
            fs.writeFileSync(path.join(output, `${image}-max-payload.bin`), payload);
            capacityRows.push([image, width, height, nzAC, encoderLimit, size, bits,
                (bits / (width * height)).toFixed(8), (bits / nzAC).toFixed(8), size + 1, nextStatus]);
            console.log(`${image}: ${size} bytes, nzAC=${nzAC}, ${(bits / nzAC).toFixed(6)} bpnzAC`);
            found = true;
            break;
        }
        nextStatus = result.status;
    }
    assert(found, `${coverName}: no positive payload recovered exactly`);
    for (const [index, rate] of rates.entries()) {
        const bytes = pilotSizes[index];
        const bits = bytes * 8;
        rateRows.push([image, rate, bytes, bits, (bits / (width * height)).toFixed(8), nzAC,
            (bits / nzAC).toFixed(8)]);
    }
}

writeCsv("capacity.csv", capacityRows);
writeCsv("pilot-bpnzac.csv", rateRows);
writeCsv("attempts.csv", attempts);
console.log(`Wrote F5 capacity results to ${output}`);
