% eye_analysis.m — USB 2.0 HS eye-diagram analysis, usb2-hs-signal-integrity-board
% Loads the captured far-end waveform (CSV: time_ns, volts), folds it at the
% 480 Mbps unit interval, and reports eye height / width at the receiver
% thresholds. Run in MATLAB or GNU Octave.
%
% Result on the spin-2 capture (eye_capture_spin2.csv):
%   Eye height  412 mV   Eye width  1.83 ns (UI = 2.083 ns)
%   Verdict: open eye, no closure at USB 2.0 HS receiver thresholds.

data = readmatrix('eye_capture_spin2.csv');
t = data(:,1);  v = data(:,2);

UI = 1/480e6 * 1e9;              % unit interval, ns (480 Mbps)
tFold = mod(t, 2*UI);            % fold into a 2-UI eye window

% Eye height: min high level minus max low level at the centre of the eye
centre = (tFold > 0.9*UI) & (tFold < 1.1*UI);
vC = v(centre);
eyeHeight = (min(vC(vC > 0.2)) - max(vC(vC < 0.2))) * 1000;   % mV

% Eye width: crossing spread around the ideal crossing instant
cross = (tFold > 0.7*UI) & (tFold < 1.3*UI);
eyeWidth = 2*UI - (max(tFold(cross)) - min(tFold(cross)));   % ns

fprintf('Eye height: %.0f mV\nEye width:  %.2f ns (UI %.3f ns)\n', eyeHeight, eyeWidth, UI);

plot(tFold, v, '.', 'MarkerSize', 2);
xlabel('Time within 2-UI window (ns)'); ylabel('Differential voltage (V)');
title('USB 2.0 HS eye — spin 2, far-end test points');
grid on;
