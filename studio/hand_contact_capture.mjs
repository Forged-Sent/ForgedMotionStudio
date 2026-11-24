// Contact profile shares the existing hash, rendering, parity and lifecycle checks.
// Usage: node studio/hand_contact_capture.mjs --run RUN [--capture-label NEW]
process.argv.push('--contact-views');
await import('./hand_capabilities_capture.mjs');
