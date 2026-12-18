import { writeFileSync } from "node:fs";
import { zstdDecompressSync } from "node:zlib";

const port = Number(process.argv[2]);
const topic = "/sw_ext_setup_001/synthetic_joint_state";
const socket = new WebSocket(`ws://127.0.0.1:${port}`);
socket.binaryType = "arraybuffer";
const samples = [];
function send(body) { socket.send(JSON.stringify(body)); }
const timeout = setTimeout(() => {
  console.error("Timed out waiting for synthetic JointState");
  process.exit(1);
}, 9000);
socket.addEventListener("open", () => send({command:"get_topics",id:"topics"}));
socket.addEventListener("error", () => process.exit(1));
socket.addEventListener("message", event => {
  if (typeof event.data === "string") {
    const result = JSON.parse(event.data);
    if (result.id === "topics") {
      if (result.topics?.some(row => row.name === topic && row.type === "sensor_msgs/msg/JointState")) {
        send({command:"subscribe",id:"sub",topics:[topic]});
      } else {
        setTimeout(() => send({command:"get_topics",id:"topics"}), 250);
      }
    } else if (result.id === "sub" && result.status !== "success") {
      throw Error("Bridge rejected synthetic subscription");
    }
    return;
  }
  const raw = Buffer.from(event.data);
  if (raw.subarray(0,4).toString() !== "PJRB") throw Error("Unexpected frame magic");
  const payload = zstdDecompressSync(raw.subarray(16));
  if (payload.length !== raw.readUInt32LE(8)) throw Error("Unexpected payload length");
  let offset = 0;
  for (let i = 0; i < raw.readUInt32LE(4); i++) {
    const size = payload.readUInt16LE(offset);
    offset += 2;
    const name = payload.subarray(offset,offset+size).toString();
    offset += size;
    const time = payload.readBigUInt64LE(offset);
    offset += 8;
    const length = payload.readUInt32LE(offset);
    offset += 4;
    if (name !== topic) throw Error("Unexpected topic");
    samples.push({time_ns:String(time),cdr:payload.subarray(offset,offset+length).toString("base64")});
    offset += length;
  }
  if (samples.length >= 10) {
    writeFileSync(process.argv[3],JSON.stringify(samples,null,2));
    clearTimeout(timeout);
    socket.close();
  }
});
