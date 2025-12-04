one = { 'inp': 'Select ADC Input',
'trig-b': 'Select Trigger-B Output',
'servo-out': 'Select Servo Output',
'output': 'Select Digital Output with ScopeHist, RunAveHist, eng in range',
'output-search': 'Select Output with ScopeHist, HistMaskedTiming, eng in range',
'output-veto': 'Select Output with ScopeHist, HistDataValid & HistFIFOFull',
'output-fifo': 'Select Output with HistFIFORdEn, HistDataValid & HistFIFOProgFull',
'trig-b-servo': 'Trigger B output with OTD for servo',
'reset-det-out': 'Reset Detector Output'
}

four = {
'inp': 'Select ADC Input',
'trig-b': 'Select Trigger-B Output',
'servo-out': 'Select Servo Output with Det Reset and Real Event (default)',
'servo-out-rst-eve': 'Select Servo Output with Det Reset and Real Event',
'servo-out-glc-eve': 'Select Servo Output with Glitch Active and Real Event',
'servo-out-cal-eve': 'Select Servo Output with Event exclude Cal and Real Event',
'servo-out-rst-glc': 'Select Servo Output with Det Reset and Glitch Active',
'gdet': 'Glitch Det Gradient with Det Reset (defautl)',
'gdet-glob-rst': 'Glitch Det Gradient with Global Reset',
'gdet-det-rst': 'Glitch Det Gradient with Det Reset',
'diff1': 'Trigger B 1st differential',
'diff1-otd': 'Trigger B 1st differential with Over thres signals',
'diff2': 'Trigger B 2nd differential',
'diff2-top': 'Trigger B 2nd differentai l top bits',
'servo-feedback': 'Servo Feed back gradient error in 0.25 of LSB resolution',
'servo-grad-est': 'Servo Gradient Estimate (Fine) with Event, PWL Update, Combined Accumulate',
'fine-est-eve-upd ': 'Fine Servo Gradient Estimate with Event, PWL Update, Combined Accumulate',
'fine-est-accum': 'Fine Servo Gradient Estimate with Acc Upd or Glitch, Acc Eve Or Rst, Combined Accumulate',
'fine-est-bad': 'Fine Servo Gradient Estimate with Over-range Gradient, PWL Update, Combined Accumulate',
'fine-ot-acc': 'Fine Servo Gradient Estimate with Over Thres, Acc Eve Or Rst, Combined Accumulate',
'gross-est-eve-upd': 'Gross Servo Gradient Estimate with Event, PWL Update, Combined Accumulate',
'gross-est-accum': 'Gross Servo Gradient Estimate with Acc Upd or Glitch, Acc Eve Or Rst, Combined Accumulate',
'gross-est-bad': 'Gross Servo Gradient Estimate with Over-range Gradient, PWL Update, Combined Accumulate',
'gross-ot-acc': 'Gross Servo Gradient Estimate with Over Thres, Acc Eve Or Rst, Combined Accumulate',
'reset-det': 'Reset Detector',
'trig-b-servo': 'Trigger B output with OTD for servo',
'trig-c': 'Trigger C differential',
'reset-det-out': 'Reset Detector Output'
}

zero = { 'inp': 'ADC Input', 'digital': 'Digital', 'all-resets': 'All Channel Resets', 'reset-detector': 'All Detector Resets'}

stream_types = {
	0: zero,
	1: one, 2: one, 3: one,
	4: four, 5: four,
}

configs = {
	'reset': {
		0: [0, 0, 'digital'],
		1: [0, 0, 'inp'],
		2: [0, 0, 'reset-det-out'],
		3: [0, 0, 'servo-out'],
		4: [0, 0, 'servo-grad-est'],
		5: [0, 0, 'reset-det'],
	},

	'trigger-b': {
		0: [0, 0, 'digital'],
		1: [0, 0, 'inp'],
		2: [0, 0, 'trig-b'],
		3: [0, 0, 'servo-out'],
		4: [0, 0, 'diff1'],
		5: [0, 0, 'diff2'],
	},

	'servo-debug': {
		0: [0, 0, 'digital'],
		1: [0, 0, 'inp'],
		2: [0, 0, 'trig-b'],
		3: [0, 0, 'servo-out'],
		4: [0, 0, 'servo-feedback'],
		5: [0, 0, 'servo-grad-est'],
	},

	'ch0-4': {
		0: [0, 0, 'digital'],
		1: [0, 0, 'inp'],
		2: [0, 1, 'inp'],
		3: [0, 2, 'inp'],
		4: [0, 3, 'inp'],
		5: [0, 4, 'inp'],
	},

	'ch4-8': {
		0: [0, 0, 'digital'],
		1: [0, 4, 'inp'],
		2: [0, 5, 'inp'],
		3: [0, 6, 'inp'],
		4: [0, 7, 'inp'],
		5: [0, 8, 'inp'],
	},
}


# X3M
x3m_zero = {
	'inp': 'ADC Input',
	'reset-det-out': 'ADC after Reset detector',
	'trig-b': 'Trigger-B Output',
	'servo-out': 'Servo Output',
	'output': 'Digital Output',
	'diff1': 'Trigger B 1st differential',
	'fast-diff1': 'Trigger B Fast 1st differential',
	'diff2': 'Trigger B 2nd differential',
	'servo-feedback': 'Servo Feed back gradient error in 0.25 of LSB resolution',
	'servo-grad-est': 'Servo Gradient Estimate (Fine)',
	'gross-grad-est': 'Servo Gradient Estimate (Coarse)',
	'reset-det': 'Reset Detector differential',
	'trig-c': 'Trigger-C differential',
	'gdet': 'Glitch Detector differential',
	'alt': 'Override alternate',
}

x3m_five = {
	'inp': 'ADC Input',
	'dig-3-bit': '3 bit digital data associate with other streames',
	'dig-5-bit': '5 bit digital data associate with other streames',
	'extra-dig': 'Extra dig (currently 4 bit digital + fine time)',
	'alt': 'Override alternate',
}

x3m_stream_types = {
	0: x3m_zero,
	1: x3m_zero, 2: x3m_zero, 3: x3m_zero,
	4: x3m_zero, 5: x3m_five,
}


x3m_configs = {
	'reset': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'reset-det'],
		2: [0, 0, 'reset-det-out'],
		3: [0, 0, 'servo-out'],
		4: [0, 0, 'servo-grad-est'],
		5: [0, 0, 'dig-3-bit'],
	},

	'trigger-b': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'trig-b'],
		2: [0, 0, 'servo-out'],
		3: [0, 0, 'diff1'],
		4: [0, 0, 'diff2'],
		5: [0, 0, 'dig-3-bit'],
	},

	'servo-debug': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'trig-b'],
		2: [0, 0, 'servo-out'],
		3: [0, 0, 'servo-feedback'],
		4: [0, 0, 'servo-grad-est'],
		5: [0, 0, 'dig-3-bit'],
	},

	'rst-xtk': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'servo-out'],
		2: [0, 1, 'inp'],
		3: [0, 1, 'servo-out'],
		4: [0, 0, 'reset-det-out'],
		5: [0, 0, 'dig-3-bit'],
	},

	'ch0-1': {
		0: [0, 0, 'inp'],
		5: [0, 1, 'inp'],
	},

}


# X4
v7zero = {
	'inp': 'ADC Input',
	'reset-det-out': 'ADC after Resett detecor',
	'trig-b': 'Trigger-B Output',
	'servo-out': 'Servo Output',
	'output': 'Digital Output',
	'diff1': 'Trigger B 1st differential',
	'fast-diff1': 'Trigger B Fast 1st differential',
	'diff2': 'Trigger B 2nd differential',
	'servo-feedback': 'Servo Feed back gradient error in 0.25 of LSB resolution',
	'servo-grad-est': 'Servo Gradient Estimate (Fine)',
	'gross-grad-est': 'Servo Gradient Estimate (Coarse)',
	'reset-det': 'Reset Detector differential',
	'trig-c': 'Trigger-C differential',
	'gdet': 'Glitch Detector differential',
	'xtk-out-corr': 'Crosstalk correction output',
}

v7six = {
	'inp': 'ADC Input',
	'reset-det-out': 'ADC after Resett detecor',
	'trig-b': 'Trigger-B Output',
	'servo-out': 'Servo Output',
	'output': 'Digital Output',
	'xtk-event-hgt': 'Crosstalk event list heights',
	'xtk-event-ts': 'Crosstalk event List time stamps',
	'xtk-out-uncorr': 'Crosstalk block outout without correction',
	'xtk-out-corr': 'Crosstalk correction block corrected output',
	'xtk-correction': 'Crosstalk correction',
	'xtk-ts': 'Crosstalk Time Stamp',
	'xtk-ts-out': 'Xtk Event List from this channel (Timestamps)',
	'xtk-hgt-out': 'Xtk Event List from this channel (Heights)',
}

v7twelve = {
	'inp': 'ADC Input',
	'reset-det-out': 'ADC after Resett detecor',
	'trig-b': 'Trigger-B Output',
	'servo-out': 'Servo Output',
	'output': 'Digital Output',
	'dig-5-bit': '5 bit digital data associated with streams 0..2',
	'dig-4-bit': '4 bit digital data associated with streams 0..3',
	'extra-dig': 'Extra digital data (currently fine time only)',
	'dig-all': 'All channel digital data',	
}

v7thirteen = {
	'inp': 'ADC Input',
	'reset-det-out': 'ADC after Resett detecor',
	'trig-b': 'Trigger-B Output',
	'servo-out': 'Servo Output',
	'output': 'Digital Output',
	'dig-5-bit': '5 bit digital data associated with streams 3..5',
	'dig-4-bit': '4 bit digital data associates with other streams 4..7',
	'dig-2-bit': '2 bit digital data associated with other streams 0..6 for 8 stream mode',
	'dig-all': 'All channel digital data',
}

v7fourteen = {
	'dig-5-bit': '5 bit digital data associated with streams 6..8',
	'dig-4-bit': '4 bit digital data associated with streams 8..11',
	'dig-2-bit': '2 bit digital data associated with streams 0..6',
	'extra-dig': 'Extra dig (currently fine time)',
	'dig-all': 'All channel digital data',
}

v7fifteen = {
	'dig-5-bit': '5 bit digital data associated with streams 9..11',
	'dig-2-bit': '2 bit digital data associated with streams 7..13',
	'extra-dig': 'Extra dig (currently fine time)',
	'all-det-reset': 'Detector reset input from all channels',
	'all-reset-detector': 'Reset Detector DetReset from all channels',
	'all-raw-event': 'Raw Event from all channels',
	'all-reset-and-event': '8 DetReset and 8 Raw Event',
}


v7_stream_types = {
	0: v7zero, 1: v7zero, 2: v7zero, 3: v7zero, 4: v7zero, 5: v7zero,
	6: v7six, 7: v7six, 8: v7six, 9: v7six, 10: v7six, 11: v7six, 
	12: v7twelve,
	13: v7thirteen,
	14: v7fourteen,
	15: v7fifteen,
}


v7_configs = {
	'reset': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'reset-det'],
		2: [0, 0, 'reset-det-out'],
		3: [0, 0, 'servo-out'],
		4: [0, 0, 'servo-grad-est'],
		5: [0, 0, 'gdet'],
		12: [0, 0, 'dig-5-bit'],
		13: [0, 0, 'dig-5-bit'],
	},

	'trigger-b': {
		0: [0, 0, 'inp'],
		1: [0, 0, 'trig-b'],
		2: [0, 0, 'servo-out'],
		3: [0, 0, 'diff1'],
		4: [0, 0, 'diff2'],
		5: [0, 0, 'fast-diff1'],
		12: [0, 0, 'dig-5-bit'],
		13: [0, 0, 'dig-5-bit'],
	},

	'ch0-9': {
		0: [0, 0, 'inp'],
		1: [0, 1, 'inp'],
		2: [0, 2, 'inp'],
		3: [0, 3, 'inp'],
		4: [0, 4, 'inp'],
		5: [0, 5, 'inp'],
		6: [0, 6, 'inp'],
		7: [0, 7, 'inp'],
		8: [0, 8, 'inp'],
		9: [0, 9, 'inp'],
		10: [0, 9, 'inp'],
		11: [0, 9, 'inp'],
		12: [0, 9, 'dig-5-bit'],
		13: [0, 9, 'dig-5-bit'],
		14: [0, 9, 'dig-5-bit'],
		15: [0, 0, 'dig-5-bit'],
	},

	'reset-det-all': {
		0: [0, 0, 'reset-det-out'],
		1: [0, 1, 'reset-det-out'],
		2: [0, 2, 'reset-det-out'],
		3: [0, 3, 'reset-det-out'],
		4: [0, 4, 'reset-det-out'],
		5: [0, 5, 'reset-det-out'],
		6: [0, 6, 'reset-det-out'],
		7: [0, 7, 'reset-det-out'],
		8: [0, 8, 'reset-det-out'],
		9: [0, 9, 'reset-det-out'],
		10: [0, 9, 'reset-det-out'],
		11: [0, 9, 'reset-det-out'],
		12: [0, 9, 'dig-5-bit'],
		13: [0, 9, 'dig-5-bit'],
		14: [0, 9, 'dig-5-bit'],
		15: [0, 0, 'dig-5-bit'],
	},

	'event-xtk': {
		0: [0, 0, 'xtk-out-corr'],
		1: [0, 1, 'xtk-out-corr'],
		2: [0, 2, 'xtk-out-corr'],
		3: [0, 3, 'xtk-out-corr'],
		4: [0, 4, 'xtk-out-corr'],
		5: [0, 5, 'xtk-out-corr'],
		6: [0, 6, 'xtk-out-corr'],
		7: [0, 7, 'xtk-out-corr'],
		8: [0, 8, 'xtk-out-corr'],
		9: [0, 9, 'xtk-out-corr'],
		10: [0, 9, 'xtk-out-corr'],
		11: [0, 9, 'xtk-out-corr'],
		12: [0, 9, 'dig-5-bit'],
		13: [0, 9, 'dig-5-bit'],
		14: [0, 9, 'dig-5-bit'],
		15: [0, 0, 'dig-5-bit'],
	}
}


class ScopeTypes:

	_generation = None

	def __init__(self, generation):
		self.g = generation

	def streamtypes(self):
		if self.g.get('generation') == 3:
			return v7_stream_types
		elif self.g.get('generation') == 2:
			return x3m_stream_types
		else:
			return stream_types

	def configs(self):
		if self.g.get('generation') == 3:
			return v7_configs
		elif self.g.get('generation') == 2:
			return x3m_configs
		else:
			return configs
