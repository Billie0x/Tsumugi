function draws() {
	try { return !!document.createElement("canvas").getContext("webgl"); } catch { return false; }
}

function loop() {
	const start = performance.now();
	let sum = 0;
	for (let i = 0; i < 3e7; i++) sum = (sum + i * 7) | 0;
	return Math.round(performance.now() - start);
}

// WebKit only shows devices to pages from https, which leaves out pages made from data.
async function devices() {
	if (location.protocol === "https:") return (await navigator.mediaDevices?.enumerateDevices())?.map(device => device.kind);
}

function traits(scope = globalThis) {
	const { userAgent, appVersion, platform, vendor } = scope.navigator;
	return { wasm: typeof scope.WebAssembly === "object", calls: typeof scope.RTCPeerConnection === "function", userAgent, appVersion, platform, vendor };
}

async function probe() {
	const found = await devices();
	return { ...traits(), webgl: draws(), voice: found?.includes("audioinput") ?? null, video: found?.includes("videoinput") ?? null, opener: !!window.opener, sent: document.documentElement.dataset.agent, origin: location.origin };
}
