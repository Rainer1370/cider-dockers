define(['backbone', 'models/calibrationcommand', 'utils/kvcollection'], function(Backbone, CalibrationCommand, KVCollection) {

	var TriggerB = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},

		_command: 'xspress3 set-trigger-b',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			'arm-thresh': 'Arm threshold (diff1)',
			'end-thresh': 'End threshold (diff1), usually 1/2 arm threshold',
			'rearm-thresh': 'Re-arm threshold (diff2)',
			'diff1-sep': 'Diff1 separation',
			'diff2-sep': 'Diff2 separation',
			'data-delay': 'Data delay set to align start of CFD with start of event',
			'cfd-width': 'Width of CFD event, set to cover most of rising edge',
			'otd-sep': 'Separate delay control for Over threshold Discriminator signal, to set OTD signal to start just after CFD signal start',
			'over-stretch': 'Over threshold event stretch',
			'over-trim': 'Over threshold event trim',

			ave2: 'Form running sum of 2 samples to use in differential calculations',
			ave4: '4 samples',
			ave8: '8 samples',
			'cfd-adjust-start': 'Adjust CFD event start in default timing mode',
			'cfd-adjust-stop': 'Adjust CFD event stop in default timing mode',
			'otd-adjust-start': 'Adjust OTD thresh event start in default timing mode',
			'otd-adjust-stop': 'Adjust OTD thresh event start in default timing mode',
			'two-over': 'Require two consecutive gradient samples to be over threshold to trigger. Not particularly useful with longer differential separations',
			split: 'Split event signal if see second trigger. However tail correction does not the work, so of limited use',
			combined: 'Combine with other triggers (for future expansion)',
			'enb-cfd': 'Enable Just CFD (default both)',
			'enb-otd': 'Enable Just Over threshold (default both)',
			'end-div-2': 'Make End Threshold from max gradient divided 2. This reduces the width of the raw OTD signal and reduces the time walk for the end of the OTD signal with varying event height. This is now the normal mode of operation.',
			'end-div-4': 'Make End Threshold from max gradient divided 4',	
			'no-split-otd': 'Disable splitting of OTD signal for close events',
			'fast-ave2': 'Faster diff1 for OTD with averaging 2',
			'fast-ave4': 'Faster diff1 for OTD with averaging 4',
			'fast-ave8': 'Faster diff1 for OTD with averaging 8',
			'fast-sep': ' Faster diff1 for OTD differential separation',
			'fast-align': 'Faster diff1 for OTD max diff align offset',
			'fast-arm': 'Faster diff1 for OTD arm threshold',
			'fast-end': 'Faster diff1 for OTD end threshold',
			'vary-cfd': 'Enable Variable width CFD signal using this delay from Gradient fall to CFD end',
			'split-touching': 'Split touching events when using Variable width CFD mode',
			'fast-diff2': 'Use Fast Diff1 as source for 2nd differential',

		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['arm-thresh', { pattern: 'number' }],
			['end-thresh', { pattern: 'number' }],
			['rearm-thresh', { pattern: 'number' }],
			['diff1-sep', { pattern: 'number' }],
			['diff2-sep', { pattern: 'number' }],
			['data-delay', { pattern: 'number' }],
			['cfd-width', { pattern: 'number' }],
			['otd-sep', { pattern: 'number' }],
			['over-stretch', { pattern: 'number' }],
			['over-trim', { pattern: 'number' }],
		],

		_equals: {
			ave2: null,
			ave4: null,
			ave8: null,
			'cfd-adjust-start': { pattern: 'number' },
			'cfd-adjust-stop': { pattern: 'number' },
			'otd-adjust-start': { pattern: 'number' },
			'otd-adjust-stop': { pattern: 'number' },
			'two-over': null,
			split: null,
			combined: null,
			'enb-cfd': null,
			'enb-otd': null,
			'end-div-2': null,
			'end-div-4': null,
			'fast-ave2': null,
			'fast-ave4': null,
			'fast-ave8': null,
			'fast-sep': { pattern: 'number' },
			'fast-align': { pattern: 'number' },
			'fast-arm': { pattern: 'number' },
			'fast-end': { pattern: 'number' },
			'vary-cfd': { pattern: 'number' },
			'split-touching': null,
			'fast-diff2': null,
		},
	})



	var TriggerC = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},

		_command: 'xspress3 set-trigger-c',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			'arm-thresh': 'Arm threshold (usually 5 sigma)',
			'end-thresh': 'End threshold (usually 1/2 arm threhsold)',
			'diff1-sep': 'Separation for first differential',
			'over-thresh': 'Over threshold for servo event signal delay adjusted to make the OTD servo signal start in the required place, a few cycles before the trigger-B event signal',
			'over-thresh-stretch': 'Over threshold for servo Stretch to extend the OTD signal to end at the require point. If the raw signal is too long, a short stretch may still be useful with a longer trim to prevent notches in the signal for small events with the gradient near the thresholds',
			'over-thresh-trim': 'Over Threshold for servo Trim, shortens the signal. These event signals running into each other is less of a concern than for the main trigger, as it just masks servo error accumulation',

			ave4: 'Running average of 4',
			ave8: 'Running average of 8',
			ave16: 'Running average of 16',
			'two-over': 'Two over threshold mode',
			'enb-negative': 'With the threshold set to 5σ this is usually unnecessary. If there is a need to detect very small events very near the noise threshold, the threshold can be set lower accepting some nuisance noise triggers. If these are only occurring on +ve triggers, this may bias the servo. This qualifier enables a symmetric￼trigger on negative excursions to fairly remove +ve and –ve excursions, potentially preventing servo bias',
			'ignore-glitch': 'Ignore triggers near at ends of glitch padding.',
			'use-det-reset-b': 'Det Reset masks Trigger-B events (usually not necessary)',
			'use-det-reset-c': 'Det Reset masks Trigger-C events (usually not necessary)',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['arm-thresh', { pattern: 'number' }],
			['end-thresh', { pattern: 'number' }],
			['diff1-sep', { pattern: 'number' }],
			['over-thresh', { pattern: 'number' }],
			['over-thresh-stretch', { pattern: 'number' }],
			['over-thresh-trim', { pattern: 'number' }],
			// ['', { pattern: 'number '}],
		],

		_equals: {
			ave4: null,
			ave8: null,
			ave16: null,
			'two-over': null,
			'enb-negative': null,
			'ignore-glitch': null,
			'use-det-reset-b': null,
			'use-det-reset-c': null,
		},
	})


	var Ringing = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},

		_command: 'xspress3 set-ringing',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			scaling1: 'Scaling for 1st correction tap (-0.5 to +0.5)',
			delay1: 'Delay for 1st correction tap (3..34)',
			scaling2: 'Scaling for 2nd correction tap (-0.5 to +0.5)',
			delay2: 'Delay for 2nd correction tap (3..34)',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['scaling1', { pattern: 'number' }],
			['delay1', { pattern: 'number' }],
			['scaling2', { pattern: 'number' }],
			['delay2', { pattern: 'number' }],
		],

	})


	var Gain = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
			scaling: 1,
		},

		_command: 'xspress3 set-scaling',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			scaling: 'Scale factor, should be 0.5 > 2.0. > 2.0 can cause overflow',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['scaling', { pattern: 'number' }],
		],
	})


	var Servo = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
			'div-64k': true,
			stretch: true,
			'stretch-value': 32,
			'pre-gap': true,
			'pre-gap-value': 15,
		},

		_command: 'xspress3 set-servo',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',

			'div-512': 'Enable servo diviing gradient error by 512',
			'div-1k': 'Enable servo diviing gradient error by 1k',
			'div-4k': 'Enable servo diviing gradient error by 4k',
			'div-16k': 'Enable servo diviing gradient error by 16k',
			'div-32k': 'Enable servo diviing gradient error by 32k',
			'div-64k': 'Enable servo diviing gradient error by 64k',
			'div-128k': 'Enable servo diviing gradient error by 128k',
			'div-256k': 'Enable servo diviing gradient error by 256k',
			stretch: 'Set linear servo to stretch event by additional number of cycles',
			'pre-gap': 'Set linear server gap before event to number of cycles',
			'mask-glitch': 'Servo ignores gradient during glitch padding',
			'pwl-64': 'Enable PWL server 64 long straights',
			'pwl-128': 'Enable PWL server 1268 long straights',
			'pwl-256': 'Enable PWL server 256 long straights',
			'pwl-512': 'Enable PWL server 512 long straights',
			'pwl-mon': 'Disable PWL code but store gradients. This test feature operates the servo as a simple linear servo but stores the gradients measures with time after reset. Only useful if the divide ratio is set small enough to make the gradient track quickly',
			test: 'Alternate Test Mode which disable the servo loop, but still allows the gradient error to be viewed in the scope functionality',
			'err-limit': 'Limit servo gradients error feedback to within +/- value',
			'cal-x1': 'Servo from calibration events, exclude > limit x 1',
			'cal-x2': 'Servo from calibration events, exclude > limit x 2',
			'cal-x4': 'Servo from calibration events, exclude > limit x 4',
			'cal-x8': 'Servo from calibration events, exclude > limit x 8',
			'clear-on-upd': 'Clear Event tail accumulation on PWL Update',
			'acc-on-upd': 'Accumulate Event Tail during PWL Update',
			'grad-limit': 'Limit Gradient Estimate to within +- value to help stop the servo getting grossly lost',
			'glob-adj-size': 'Enable Glob grad servo, adjust size0..3=>2,4,8 or 16',
			'glob-adj-posn': 'Enable Glob grad servo, set average posn in chunks',
			'glob-adj-div': 'Additional div in number of bits for average (default 0)',
			'adc-top4': 'Use Top 4 ADC bits to make different tabled for the PWL servo',
			'glitch-as-reset': 'Also treat Glitch (ideally from GlobalReset Active) as reset and restart servo',
			'stretch-time': 'For use top servo, use 1024 chunks after chunk 64',
			'mask-glob-glitch': 'Mask update during global glitch when using global reset level active mode',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }]
		],

		_equals: {
			'div-512': null,
			'div-1k': null,
			'div-4k': null,
			'div-16k': null,
			'div-32k': null,
			'div-64k': null,
			'div-128k': null,
			'div-256k': null,
			stretch: { pattern: 'number' },
			'pre-gap': { pattern: 'number' },
			'mask-glitch': null,
			'pwl-64': null,
			'pwl-128': null,
			'pwl-256': null,
			'pwl-512': null,
			'pwl-mon': null,
			test: null,
			'err-limit': { pattern: 'number' },
			'cal-x1': null,
			'cal-x2': null,
			'cal-x4': null,
			'cal-x8': null,
			'clear-on-upd': null,
			'acc-on-upd': null,
			'grad-limit': { pattern: 'number' },
			'glob-adj-size': { pattern: 'number' },
			'glob-adj-posn': { pattern: 'number' },
			'glob-adj-div': { pattern: 'number' },
			'adc-top4': null,
			'glitch-as-reset': null,
			'stretch-time': null,
			'mask-glob-glitch': null,
		},
	})


	var Servo2 = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,

			'otd-servo': true,
		},

		_command: 'xspress3 set-servo2',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',

			'restart-on-run': 'Force servo restart on Rising edge of Run',
			'otd-servo': 'Use OTD servo event from Trigger-C a swell to mask accumulation of gradient error',
			'reset-stretch': 'By default the reset stretch is the same as the event stretch. Particularly when not using a PWL servo, it may be useful to make the reset signal stretch longer then the event stretch',
			dither: 'With a fixed stretch time, the first even tail correction value used will always be the same value. The last value depends on when the next event arrives. Any error this first value will always be accumulated. By dithering the start point, the end of the stretched event signal can be shorten by 0...2n-1 causing different values to be accumulated, averaging any errors (0=>no dither, 1=> 0..-1, 2=> 0..-3, 5=>0..-31)',
			'reset-stretch': 'Reset signal stretch different from event stretch',
			'reset-pre': 'Set masking of accumulation to start 0..31 cycle before reset is asserted. Increase stretch to suit',
			'gr-pre-time': 'Pre-time for global Reset Active',
			'gr-stretch': 'Stretch for global reset active',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }]
		],

		_equals: {
			'restart-on-run': null,
			'otd-servo': null,
			'reset-stretch': { pattern: 'number' },
			dither: { pattern: 'number' },
			'reset-pre': { pattern: 'number' },
			'gr-pre-time': { pattern: 'number' },
			'gr-stretch': { pattern: 'number' },
		},
	})


	var ResetDetector = CalibrationCommand.extend({
		// Vortex
		defaults: {
			path: 0,
			channel: -1,
			sep: true,
			'sep-value': 3,
			'diff-thres': true,
			'diff-thres-value': -2550,
			'data-delay': true,
			'data-delay-value': 45,
			sum2: true,
			'diff': true,
			'diff-value': -1000,
			'hold-off': true,
			'hold-off-value': 10,
		},
		

		_command: 'xspress3 set-reset-det',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			sep: 'Separation for differential reset detection (1..16)',
			'diff-thres': 'Threshold for differential reset detection',
			'data-delay': 'Delay for data to align reset start (0..63)',
			sum2: 'Sum 2 points for differential',
			sum4: 'Sum 4 points for differential',
			fixed: 'Fixed width raw reset specified',
			diff: 'End reset when gradient returns less negative than this threshold, need retrigger hold-off',
			level: 'End reset when ADC reaches specified ADC value, need retrigger hold-off',
			'hold-off': 'Retrigger hold-off time in ticks'
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }]
		],

		_equals: {
			sep: { range: [1,16] },
			'diff-thres': { pattern: 'number' },
			'data-delay': { range: [0,63] },
			sum2: null,
			sum4: null,
			fixed: { pattern: 'number' },
			diff: { pattern: 'number' },
			level: { pattern: 'number' },
			'hold-off': { pattern: 'number' },
		},

	})



	var ResetCorrector = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
			stretch: 65,
			extend: true,
			'extend-value': 100,
		},
		

		_command: 'xspress3 set-reset-corr',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			stretch: 'Reset stretch time in clock cycles',
			delay: 'Delay reset 0..15 cycles for use with reset input',
			'req-thres': 'Threshold for generating reset request',
			extend: 'Extends reset signal until ADC > value',
			'tail-sub': 'Enable tail subtraction',
			binary: 'Expect binary files',
			swap: 'Swap bytes',
			'from-local-file': 'Get tail from local file',
			zero: 'Create zero data',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['stretch', { pattern: 'number' }],
		],

		_equals: {
			delay: { range: [0,15] },
			'req-thres': { pattern: 'number' },
			extend: { pattern: 'number' },
			'tail-sub': null,
			binary: null,
			swap: null,
			'from-local-file': { pattern: 'filepath' },
			zero: null,
		},

	})


	var FormatRun = CalibrationCommand.extend({
		defaults: {
			stretch: 65,
			extend: 100,
		},
		

		_command: 'xspress3 format-run',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',

		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {

		},

	})


	var ChanCont = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
			'shift-eng': true,
			'shift-eng-value': 2,
		},
		

		_command: 'xspress3 set-chan-cont',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',

			alt: 'Input data from alternate channel (default with no source qualifier is to use this channels ADC)',
			mux: 'Input data from channel multiplexer',
			pb0: 'Input data from Playback Stream 0',
			pb1: 'Input data from Playback Stream 1',
			'pb-chan': 'Input from playback stream = chan number xspress4 only',
			'inv-data': 'Invert (1s complement) data',
			'inv-reset': 'Invert detector reset input polarity',
			'gr-masks-reset': 'Global Reset Masks Reset Tick count (when used with global reset synchronised to a beam gap)',
			'run-ave-len': 'Running average max length (0=>128, 1=>256, 2=>512, 3=>1024 default 2)',
			'shift-eng': 'Number of bit or extra precession in energy in terms of ADC LSBs -4 .. 4 (default 2)',
			'ringing-removed': 'Use data filtered to remove ringing in the averages to calculate photon energy as well as in the trigger.',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			alt: null,
			mux: null,
			pb0: null,
			pb1: null,
			'inv-data' :null,
			'inv-reset' :null,
			'gr-masks-reset' :null,
			'run-ave-len': { range: [0, 3] },
			'shift-eng': { range: [-4, 4] },
			'ringing-removed': null,
		},

	})

	var Glitch = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},
		

		_command: 'xspress3 set-glitch',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			'glitch-time': 'Enable glitch suppression for time in clock cycles',
			'glitch-thres': 'Enable glitch suppression for threshold (-ve)',
			'pre-time': 'Number of clock cycles before negative glitch to take data',
			'long-diff': 'Calculate differential from points 4 cycles apart rather than 1',
			'ev-threshx1': 'Event detector after glitch uses single over threshold1 x 1',
			'mask-glitch-event': 'Mask counting of event that occurs during glitch',
			'count-glitch-time': 'Count Glitch time as with reset dead time',
			're-trig': 'Enable Re-trigger with specified hold off time',
			'mask-bog-event': 'Mask events running into beginning of glitch and stretch glitch time to compensate',
			'bge-stretch': 'Stretch time that Event and Beginning of Glitch is looked for',
			sum2: 'Use Running sum of 2 in trigger',
			sum4: 'Use Running sum of 4 in trigger',
			sep: 'Override separation in trigger (1..16)',
			'force-event': 'Glitch Forces an event to stop and restart running averages. The event is marked, as an EOG event so usually masked (discarded).',
			'global-edge': 'Enable Glitch from global reset input rising edge',
			'global-level': 'Enable Glitch from global reset input Level',
			'bge-extend': 'Extend signal if event runs in Glitch so incorrectly padded values are ignored. New top will then be (fairly) accurate so preserving events before glitch is possible.',
			'short-padding': 'Apply Event tail correction to glitch ending in event when padding short times.',
			'bge-lookahead': 'Look for glitch soon after event as well as overlapping',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			'glitch-time': { pattern: 'number' },
			'glitch-thres': { pattern: 'number' },
			'pre-time': { pattern: 'number' },
			'long-diff': null,
			'ev-threshx1': null,
			'mask-glitch-event': null,
			'count-glitch-time': null,
			're-trig': { pattern: 'number' },
			'mask-bog-event': { pattern: 'number' },
			'bge-stretch': { pattern: 'number' },
			sum2: null,
			sum4: null,
			sep: { range: [1,16] },
			'force-event': null,
			'global-edge': null,
			'global-level': null,
			'bge-extend': null,
			'short-padding': null,
			'bge-lookahead': null,
		},

	})


	var GlitchStretch = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},
		
		_command: 'xspress3 set-glitch-stretch',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. -1 for all',
			'stretch': 'Enable glitch suppression for time in clock cycles',
			'from-trig': 'Take stretch time from event width',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			'stretch': { pattern: 'number' },
			'from-trig': null,
		},

	})


	var ADCMux = CalibrationCommand.extend({
		defaults: {
			path: 0,
			card: -1,
		},
		

		_command: 'xspress3 set-adc-mux',

		_help: {
			path: 'Xspress 3 path',
			card: 'Card No. -1 for all',
			channel: 'Channel No. 0..8',

		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['card', { pattern: 'number' }],
			['channel', { range: [0,8] }],
		],

	})


	var DTCParams = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},
		

		_command: 'xspress3 dtc set-params',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. 0..8',
			'all-event-grad': 'mA',
			'all-event-offset': 'cA',
			'in-window-grad': 'mW',
			'in-window-offset': 'cW',
			'omit-chan': 'Omit this channel',
			'use-good-event': 'Use AllGood rather than AllEvent scalar',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { range: [0,8] }],
			['all-event-grad', { pattern: 'number'}], 
			['all-event-offset', { pattern: 'number'}], 
			['in-window-grad', { pattern: 'number'}], 
			['in-window-offset', { pattern: 'number'}], 
		],

		_equals: {
			'omit-chan': null,
			'use-good-event': null,
		},

	})



	var ADCGainParams = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},
		
		_command: 'xspress3 adc-board set-gain',

		_help: {
			path: 'Xspress 3 path',
			'first-channel': 'First Channel No.',
			'no-channels': 'Number of Channels',
			'gain1': 'Stage 1 Gain',
			'gain2': 'Stage 2 Gain',
			
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['first-channel', { pattern: 'number'}], 
			['no-channels', { pattern: 'number'}], 
			['gain1', { range: [0,7] }], 
			['gain2', { range: [0,7] }], 
		],

	})

	var ADCOffsetParams = CalibrationCommand.extend({
		defaults: {
			path: 0,
			channel: -1,
		},
		
		_command: 'xspress3 adc-board set-offset',

		_help: {
			path: 'Xspress 3 path',
			'first-channel': 'First Channel No.',
			'no-channels': 'Number of Channels',
			'value': 'Offset in ADC codes',
			
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['first-channel', { pattern: 'number'}], 
			['no-channels', { pattern: 'number'}], 
			['value', { range: [0,65000] }], 
		],

	})


	var SetTermination = CalibrationCommand.extend({
		description: 'Enable 50 ohm series termination on XSPRESS3Mini and XSPRESS4 outputs',
		defaults: {
			path: 0,
			channel: -1,
		},
		
		_command: 'xspress3 adc-board set-trig-out-ter',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No.',
			bit: 'Bit mask, 1 to enable termination'
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number'}], 
			['bit', { pattern: 'number'}], 
		],

	})


	var ResetCrossTalk = CalibrationCommand.extend({
		description: 'The set-rst-xtk command allows the presence of a reset crosstalk glitch to be inferred from the presence of a reset on another channel, rather than detecting from a negative gradient. Currently it is supported only for channels within the same card. With this true, dummy event processing will be triggered by this GlobalRstActive signal. If masking of servo gradient update is required (usually true) this should be enabled using mask-glob-glitch in xspress3 set-servo',
		defaults: {
			path: 0,
			channel: -1,
			stretch: 50,
		},
		
		_command: 'xspress3 set-rst-xtk',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel No. 0..8',
			stretch: 'Stretch time',
			c0: 'From ch 0',
			c1: 'From ch 1',
			c2: 'From ch 2',
			c3: 'From ch 3',
			c4: 'From ch 4',
			c5: 'From ch 5',
			c6: 'From ch 6',
			c7: 'From ch 7',
			c8: 'From ch 8',
			c9: 'From ch 9',
			c10: 'From ch 10',
			c11: 'From ch 11',
			c12: 'From ch 12',
			c13: 'From ch 13',
			c14: 'From ch 14',
			c15: 'From ch 15',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { range: [0,8] }],
			['stretch', { pattern: 'number'}], 
		],

		_equals: {
			'edge': null,
			'pre-time': { pattern: 'number' },
			'c0': null,
			'c1': null,
			'c2': null,
			'c3': null,
			'c4': null,
			'c5': null,
			'c6': null,
			'c7': null,
			'c8': null,
			'c9': null,
			'c10': null,
			'c11': null,
			'c12': null,
			'c13': null,
			'c14': null,
			'c15': null,
		},

	})



	var EventCrossTalk = CalibrationCommand.extend({
		description: 'The set-xtk-corr command enables event crosstalk correction on XSPRESS4',
		defaults: {
			path: 0,
			channel: -1,
			length: 64,
			samples: 5,
			'min-e-agg': 100,
			'max-e-delete': 50
		},
		
		_command: 'xspress3 set-xtk-corr',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel (-1 for all)',
			length: 'Length of crosstalk correction (1..63), 0 or omit to disable xtk corr',
			samples: 'Number of samples of Xtk signature before event signal',
			'min-e-agg': 'Minimum energy of crosstalk subtract aggressor in ADC units (1...255)',
			'max-e-delete': 'Maximum energy of event to delete as noise 1..255, 0 to disable',

			'servo-delete': 'Delete both Trig-B and OTD-servo trig-C signals from servo update for nusiance triggers',
			'delete-corrected': 'Reapply processing to crosstalk corrected data to determine of events are noise triggers',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['length', { range: [0,64] }],
			['samples', { pattern: 'number' }],
			['min-e-agg', { range: [0,255] }],
			['max-e-delete', { range: [0,255] }],

		],

		_equals: {
			'servo-delete': null,
			'delete-corrected': null,
		},

	})


	var EventCrossTalkMap = CalibrationCommand.extend({
		description: 'Created fixed Crosstak source mapping data module',
		defaults: {
			path: 0,
		},
		
		_command: 'xspress3 calib xtk-fixed-map',

		_help: {
			path: 'Xspress 3 path',
			'num-chan': 'Override number of channels',
			'no-enables': 'Do not set enable bit (for viewing only)',
			'can64full': 'Full 64 element detector numberd in columns',
			'can64pb': 'Middle 4 rows of 64 element detector for playback',
			'juelich19': 'Juelich 19 element detector',
			'one2one': 'One to One mapping of channel 0..15 typically for single board test',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
		],

		_equals: {
			'num-chan': { pattern: 'number' },
			'no-enables': null,
			'can64full': null,
			'can64pb': null,
			'juelich19': null,
			'one2one': null,
		}

	})


	var GlobalReset = CalibrationCommand.extend({
		description: 'The firmware for XSPRESS3 and XSPRESS4 can generate a global reset request when any of the channel go over the specified threshold',
		defaults: {
			path: 0,
			channel: 0,

			'reset-pw': 50,
			'hold-off': 500,
			delay: 15,
			width: 120,
		},
		
		_command: 'xspress3 set-glob-rst-gen',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel (-1 for all)',
			'reset-pw': 'Detector Reset Pulse Width (80 MHz cycles)',
			'hold-off': 'Holdoff time from end of detector reset until polling Global reset Request',
			delay: 'Delay from Detector reset pulse to GR Active signal sent to all cards',
			width: 'Width of GR Active signal sent to all cards',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
			['reset-pw', { pattern: 'number' }],
			['hold-off', { pattern: 'number' }],
			['delay', { pattern: 'number' }],
			['width', { pattern: 'number' }],
		],

	})



	var SetTiming = CalibrationCommand.extend({
		description: 'Configure time framing control signal source',
		defaults: {
			path: 0,
			channel: 0,
		},
		
		_command: 'xspress3 set-timing',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel (-1 for all)',
			'ttl-veto': 'Use TTL input 1 as Veto active high to count unless inverted.',
			'ttl-both': 'Use TTL inputs 0 and 1 as Frame Zero and Veto respectively',
			'itfg': 'Internal TFG (when present)',
			'inv-veto': 'Invert Veto input, so low to count',
			'radial': 'Use radial timing signals on XSPRESS4',
			'loop-io': 'Loop TTL In 0..3 to TTL OUT 0..3 for hardware testing',
			'ttl-veto-gr': 'TTL(0) Global Reset, 1..3 = Veto',
			'ttl-all-gr': 'TTL(0)=Global reset, 1=Veto, 2=Running, 3=Paused',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			'ttl-veto': null,
			'ttl-both': null,
			'itfg': null,
			'inv-veto': null,
			'radial': null,
			'loop-io': null,
			'ttl-veto-gr': null,
			'ttl-all-gr': null,
		}

	})



	var SetSyncMode = CalibrationCommand.extend({
		description: 'Configure time framing control signal source',
		defaults: {
			path: 0,
			channel: 0,
		},
		
		_command: 'xspress3 set-sync-mode',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel (-1 for all)',
			'none': 'None',
			'lemo-radial': 'LEMO Cables radially from Box 0',
			'lemo-daisy': 'LEMO cables from box 0 including daisy-chaining',
			'idc': 'IDC header in XSPRESS3 and XSPRESS3Mini',
			'mid-plane': 'Radial Midplane LVDS in XSPRESS4 only',
			'global-reset': 'Specify that Global reset is output from this card',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			'none': null,
			'lemo-radial': null,
			'lemo-daisy': null,
			'idc': null,
			'mid-plane': null,
			'global-reset': null,
		}

	})


	var SetupClocks = CalibrationCommand.extend({
		description: 'Setup ADC clock source',
		defaults: {
			path: 0,
			channel: 0,
		},
		
		_command: 'xspress3 setup-clocks',

		_help: {
			path: 'Xspress 3 path',
			channel: 'Channel (-1 for all)',
			'xtal': 'Use Xtal of ADC board (default)',
			'int': 'Use internal FEM Clock (no ADC - as power up)',
			'ext': 'External Clock Lemo input',
			'fpga': 'Clock From FPGAs',
			'adc-cdcm61004': 'ADC board CDCM61004 (Xspress3-Mini and Xspress4 single board)',
			'adc-lmk61e2': 'ADC board LMK61E2 (Xspress3-Mini and Xspress4 single board)',
			'mp-cdcm61004': 'Mid-plane CDCM61004 (Xspress4 rack)',
			'mp-lmk61e2': 'Mid-plane LMK61E2 (Xspress4 rack)',
			'master': 'Clock Master, enable all outputs',
			'no-dither': 'Disable ADC dither feature',
			'ts-sync-run': 'Time Stamp is reset on rising edge of Run',
		},

		_rquals: [
			['path', { pattern: 'number'}], 
			['channel', { pattern: 'number' }],
		],

		_equals: {
			'xtal': null,
			'int': null,
			'ext': null,
			'fpga': null,
			'adc-cdcm61004': null,
			'adc-lmk61e2': null,
			'mp-cdcm61004': null,
			'mp-lmk61e2': null,
			'master': null,
			'no-dither': null,
			'ts-sync-run': null,
		}

	})



	return Backbone.Collection.extend(_.extend({}, KVCollection, {
		url: '/server/calibration',

		valueAttribute: 'type',
		keyAttribute: 'type',

		model: function(attrs, options) {
			var types = {
				'reset-detector': ResetDetector, 
				'reset-correct': ResetCorrector,
				'trigger-b': TriggerB,
				'trigger-c': TriggerC,
				'scaling': Gain,
				'ringing': Ringing,
				'servo': Servo,
				'servo2': Servo2,
				'format-run': FormatRun,
				'chan-cont': ChanCont,
				'glitch': Glitch,
				'glitch-stretch': GlitchStretch,
				'adc-mux': ADCMux,
				'dtc': DTCParams,
				'adc-gain': ADCGainParams,
				'adc-offset': ADCOffsetParams,
				'rst-xtk': ResetCrossTalk,
				'event-xtk': EventCrossTalk,
				'event-xtk-map': EventCrossTalkMap,
				'global-reset': GlobalReset,
				'set-timing': SetTiming,
				'set-term': SetTermination,
				'set-sync': SetSyncMode,
				'setup-clocks': SetupClocks,
			}

			return new types[attrs.type](attrs, options)
		},
	}))


})