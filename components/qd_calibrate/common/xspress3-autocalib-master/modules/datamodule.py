import ctypes
import pprint
import numpy as np
import os
import time

import logging
logger = logging.getLogger('Data Module')

path = os.path.dirname(os.path.realpath(__file__))

librt = ctypes.CDLL('librt.so', mode=ctypes.RTLD_GLOBAL)
libimg = ctypes.CDLL('{path}/../lib/libimg_mod.so'.format(path=path), mode=ctypes.RTLD_GLOBAL)
libx3 = ctypes.CDLL('{path}/../lib/libxspress3.so.1.0.0'.format(path=path))

# names = (ctypes.c_char_p*16).in_dll(libx3, 'xsp3m_scope_alt_names_s0to4')
# print 'scopes', names[1]
# exit(0)

class MissingArgument(Exception):
	pass

class ImgModException(Exception):
	pass


IMG_MOD_2D = 0
IMG_MOD_3D = 1

MOD_LABLEN = 80
MOD_TITLEN = 80
class ModuleHeader(ctypes.Structure):

	_fields_ = [('data_type', ctypes.c_int),
				('disp_type', ctypes.c_int),
				('num_x', ctypes.c_uint),
				('num_y', ctypes.c_uint),
				('version', ctypes.c_int),
				# ('padding', ctypes.c_int),
				('aspect', ctypes.c_double),
				('x_label', ctypes.c_char * (MOD_LABLEN+2)),
				('y_label', ctypes.c_char * (MOD_LABLEN+2)),
				('z_label', ctypes.c_char * (MOD_LABLEN+2)),
				('title', ctypes.c_char * (MOD_TITLEN+2)),
			   ]

class ModuleImage(ctypes.Structure):

	_fields_ = [('head', ModuleHeader), ('data', ctypes.c_uint*1)]



class ModuleHeader3d(ctypes.Structure):

	_fields_ = [('data_type', ctypes.c_int),
				('disp_type', ctypes.c_int),
				('num_x', ctypes.c_uint),
				('num_y', ctypes.c_uint),
				('num_t', ctypes.c_uint),
				('version', ctypes.c_int),
				# ('padding', ctypes.c_int),
				('aspect', ctypes.c_double),
				('x_label', ctypes.c_char * (MOD_LABLEN+2)),
				('y_label', ctypes.c_char * (MOD_LABLEN+2)),
				('t_label', ctypes.c_char * (MOD_LABLEN+2)),
				('z_label', ctypes.c_char * (MOD_LABLEN+2)),
				('title', ctypes.c_char * (MOD_TITLEN+2)),

				('labels_num', ctypes.c_int),
				('labels_size', ctypes.c_int),
				('labels_spare', ctypes.c_int),

				('data_offset', ctypes.c_int),
			   ]


class ModuleImage3d(ctypes.Structure):

	_fields_ = [('head', ModuleHeader3d), ('labels_offset', ctypes.c_int*1)]


class ScopeModuleHeaderReg(ctypes.Structure):

	_fields_ = [('chan_sel', ctypes.c_int), #32
				('src_sel', ctypes.c_int), #32
				('alternate', ctypes.c_int), #32
				]


class ScopeModuleHeader(ctypes.Structure):

	_fields_ = [('magic', ctypes.c_char * 8),
				('layout', ctypes.c_int), #32
				('num_cards', ctypes.c_int), #32
				('hw_version', ctypes.c_int), #32
				('total_lwords_per_card', ctypes.c_int),
				('num_t', ctypes.c_int),
				('card', ScopeModuleHeaderReg*8),
			   ]

class ScopeModuleImage(ctypes.Structure):

	_fields_ = [('head', ScopeModuleHeader), ('data', ctypes.c_uint*1)]


class TriggerB(ctypes.Structure):

	_fields_ = [('avemode', ctypes.c_int),
				('two_over_mode', ctypes.c_int),
				('enable', ctypes.c_int),
				('enb_otd_split', ctypes.c_int),
				('disable_split', ctypes.c_int),
				('combined', ctypes.c_int),
				('scaled_thres_mode', ctypes.c_int),
				('arm_thres', ctypes.c_int),
				('end_thres', ctypes.c_int),
				('rearm_thres', ctypes.c_int),
				('sep1', ctypes.c_int),
				('sep2', ctypes.c_int),
				('data_delay', ctypes.c_int),
				('event_time', ctypes.c_int),
				('over_thres_delay', ctypes.c_int),
				('over_thres_stretch', ctypes.c_int),
				('over_thres_trim', ctypes.c_int),
				('enb_fast_otd', ctypes.c_int),
				('fast_avemode', ctypes.c_int),
				('fast_sep1', ctypes.c_int),
				('fast_align', ctypes.c_int),
				('fast_arm_thres', ctypes.c_int),
				('fast_end_thres', ctypes.c_int),
				('enb_variable_width', ctypes.c_int),
				('variable_width_delay', ctypes.c_int),
				('enb_split_touching', ctypes.c_int),
				('enb_fast_diff2', ctypes.c_int)
				]


class DataModule(object):

	_length = 16384

	_disps = { 1: '2D', 2: '1D_XY', 3: '1D_Y' }
	_types = { 1: ctypes.c_int, 2: ctypes.c_short, 3: ctypes.c_float, 4: ctypes.c_double }

	def __init__(self, *args, **kwargs):
		if not 'module' in kwargs:
			raise MissingArgument('No module specified')

		self._module = kwargs['module']
		self._get_module_pointer()


	def _get_module_pointer(self):
		# self._module_pointer = ctypes.POINTER(ctypes.c_int)()
		self._module_pointer = ctypes.POINTER(ModuleImage)()
		name = ctypes.c_char_p(self._module)
		head = ctypes.c_void_p()
		dummy = ctypes.c_uint()

		ret = libimg._os_link(ctypes.byref(name), ctypes.byref(head), ctypes.cast(ctypes.byref(self._module_pointer), ctypes.POINTER(ctypes.c_void_p)), ctypes.byref(dummy), ctypes.byref(dummy))
		if ret == -1:
			raise ImgModException('Could not get pointer to module')

		self._mod_type = (self._module_pointer.contents.head.disp_type >> 16) & 0xFFFF
		self._display = (self._module_pointer.contents.head.disp_type >> 0) & 0xFFFF
		self._data_type = self._module_pointer.contents.head.data_type

		# Urgh :(
		if self._mod_type == IMG_MOD_3D:
			self._module_pointer = ctypes.POINTER(ModuleImage3d)()
			ret = libimg._os_link(ctypes.byref(name), ctypes.byref(head), ctypes.cast(ctypes.byref(self._module_pointer), ctypes.POINTER(ctypes.c_void_p)), ctypes.byref(dummy), ctypes.byref(dummy))
			if ret == -1:
				raise ImgModException('Could not get pointer to module')

		# hack
		if 'scope' in self._module:
			self._module_pointer = ctypes.POINTER(ScopeModuleImage)()
			ret = libimg._os_link(ctypes.byref(name), ctypes.byref(head), ctypes.cast(ctypes.byref(self._module_pointer), ctypes.POINTER(ctypes.c_void_p)), ctypes.byref(dummy), ctypes.byref(dummy))
			if ret == -1:
				raise ImgModException('Could not get pointer to module')


	def get_details(self):
		c = self._module_pointer.contents.head

		head = {
			# 'data_type': c.data_type,
			'mod_type': '3D' if self._mod_type  == IMG_MOD_3D else '2D', 
			'disp': self._disps[self._display],
			# 'type': str(self._types[self._data_type]),
			'num_x': c.num_x,
			'num_y': c.num_y,
			'x_label': c.x_label,
			'y_label': c.y_label,
			'z_label': c.z_label,
			'title': c.title,
			'version': c.version,
			'aspect': c.aspect
		}

		if self._mod_type == IMG_MOD_3D:
			head['num_t'] = c.num_t
			head['t_label'] = c.t_label

		return head


	def get_data(self, start_x=0, start_y=0, end_x=None, end_y=None, t=None):
		libimg.id_get_ptr.restype = ctypes.POINTER(self._types[self._data_type])
		c = self._module_pointer.contents.head

		if start_y is None:
			start_y = 0

		if end_x is None:
			end_x = c.num_x

		if end_y is None:
			end_y = 1

		if t is None:
			t = 0

		series = []
		for y in range(start_y, min(end_y, c.num_y)):
			ser = []
			for x in range(start_x, min(end_x, c.num_x)):
				ptr = libimg.id_get_ptr(self._module_pointer, x, y, t)
				ser.append(ptr.contents.value)

			series.append(ser)

		head = self.get_details()
		head['data'] = series
		head['sum'] = sum(series[0]) if len(series) > 0 else 0

		head['start_y'] = start_y
		head['end_y'] = end_y
		head['module'] = self._module

		return head



class ScopeModule(DataModule):

	def get_details(self):
		return {
			'ncards': 0,
			'nstreams': libx3.xsp3_scope_mod_get_nstreams(self._module_pointer)
		}


	def get_limits(self, card, stream, div=10):
		c = self._module_pointer.contents.head

		num_dig = ctypes.c_int()
		bit_posn = ctypes.c_int()
		
		ty = libx3.xsp3_scope_stream_details(self._module_pointer, card, stream, num_dig, bit_posn, None, None, None, None)
		data_type = ctypes.c_short if ty == 2 else ctypes.c_ushort

		libx3.xsp3_scope_mod_get_ptr.restype = ctypes.POINTER(data_type)
		raw = libx3.xsp3_scope_mod_get_ptr(self._module_pointer, card, stream)
		inc = libx3.xsp3_scope_mod_get_inc(self._module_pointer)

		data = np.ctypeslib.as_array(raw,shape=(c.num_t,)).astype(np.float)[0::inc]
		minv = data.min(0)
		maxv = data.max(0)
		minc = (data == 0).sum(0)
		maxc = (data == (1<<16)-1).sum(0)

		return { 
			'num_t': c.num_t,
			'min': minv,
			'max': maxv,
			'min_count': minc,
			'max_count': maxc,
		}


	def get_fft(self, card, stream, points=1024*128):
		c = self._module_pointer.contents.head

		num_dig = ctypes.c_int()
		bit_posn = ctypes.c_int()
		
		ty = libx3.xsp3_scope_stream_details(self._module_pointer, card, stream, num_dig, bit_posn, None, None, None, None)
		data_type = ctypes.c_short if ty == 2 else ctypes.c_ushort
		chan = libx3.xsp3_scope_chan(self._module_pointer, card, stream)

		libx3.xsp3_scope_mod_get_ptr.restype = ctypes.POINTER(data_type)
		raw = libx3.xsp3_scope_mod_get_ptr(self._module_pointer, card, stream)
		inc = libx3.xsp3_scope_mod_get_inc(self._module_pointer)

		y = np.ctypeslib.as_array(raw,shape=(c.num_t,)).astype(np.float)[0::inc]

		from scipy.fftpack import fft, fftfreq
		from scipy.signal import nuttall

		T = 1.0/80e6
		N = len(y)
		w = nuttall(N)

		yf = np.abs(fft(y*w, n=points))
		xf = fftfreq(yf.size, d=T)

		mi = np.argmax(yf[1:points//2])
		logger.debug('FFT Vals {y} {x}'.format(y=yf[mi], x=xf[mi]))

		return { 
			'card': card,
			'stream': '{card}-{stream}'.format(card=card, stream=stream),
			'sid': stream,
			'channel': chan,
			'yf': (yf[1:points//2]).astype(int).tolist(), 
			'xf': (xf[1:points//2]).astype(int).tolist(),
			'maxf': round(xf[mi]/1000)

		}


	def get_ffts(self, ncards=1):
		ffts = []
		for c in range(ncards):
			for i in range(det['nstreams']):
				ffts.append(self.get_fft(c, i, 1024))

		return ffts


	def get_stream(self, card, stream, start=None, length=None, save=False,reset_thresh=-1000):
		c = self._module_pointer.contents.head

		size = length or self._length
		start = start or 0
		reset_thresh = reset_thresh or -500

		libx3.xsp3_scope_stream_name.restype = ctypes.c_char_p
		label = libx3.xsp3_scope_stream_name(self._module_pointer, card, stream)
		chan = libx3.xsp3_scope_chan(self._module_pointer, card, stream)
		
		# print 'scope', 'card', card, 'stream', stream, 'channel', chan

		num_dig = ctypes.c_int()
		bit_posn = ctypes.c_int()
		
		# ty = libx3.xsp3_scope_stream_details(self._module_pointer, card, stream, ctypes.POINTER(num_dig), ctypes.pointer(bit_posn), None, ctypes.POINTER(num_extra), ctypes.POINTER(extra_posn), None)
		ty = libx3.xsp3_scope_stream_details(self._module_pointer, card, stream, num_dig, bit_posn, None, None, None, None)

		# print 'ty', ty, 'num_dig', num_dig, 'bit_posn', bit_posn

		data_type = ctypes.c_short if ty == 2 else ctypes.c_ushort

		libx3.xsp3_scope_mod_get_ptr.restype = ctypes.POINTER(data_type)
		raw = libx3.xsp3_scope_mod_get_ptr(self._module_pointer, card, stream)
		inc = libx3.xsp3_scope_mod_get_inc(self._module_pointer)

		logger.debug('Get Stream: {s} inc: {i} start: {t} size: {z}'.format(s=stream, i=inc, t=start, z=size))

		data = (np.ctypeslib.as_array(raw,shape=(c.num_t,))[0::inc])

		# Find resets
		if 'ADC' in label:
			diff = np.diff(data.astype(np.float))

			resets_raw = np.where(diff < reset_thresh)[0]
			resets_locs = np.where(np.diff(resets_raw) > 1)[0]
			resets = resets_raw[(resets_locs+1)]
			if len(resets_raw):
				resets = np.insert(resets, [0], resets_raw[0])

			resets = resets.tolist()
			if len(resets) > 4000:
				resets = resets[0:4000]
		else:
			resets = []

		if save:
			file = 'scope.asc'
			with open(file, 'w') as asc:
					asc.write("\n".join(map(str, data))+"\n")
			return { "message": "Scope stream {str} saved to {file}".format(str=stream, file=file) }


		return { 
			'card': card,
			'stream': '{card}-{stream}'.format(card=card, stream=stream),
			'sid': stream,
			'type': ty,
			'data': data[start:start+size].tolist(), 
			'channel': chan,
			'label': label,
			'num_t': c.num_t/inc,
			'resets': resets
		}


	def set_streams(self, nstreams=1):
		res = libx3.xsp3_scope_set_streams(self._module_pointer, nstreams)


	def get_streams(self, start=None, length=None, reset_thresh=None, ncards=1):
		det = self.get_details()
		size = length or self._length
		start = start or 0

		streams = []
		for c in range(ncards):
			for i in range(det['nstreams']):
				streams.append(self.get_stream(c, i, start=start, length=size, reset_thresh=reset_thresh))

		return streams




class Xspress3Generation(object):

	_types = {
		-1: 'Error',
		0: 'Xspress3',
		1: 'Xspress3V7',
		2: 'Xspress3Mini',
		3: 'Xspress4',
	}

	_path = None
	_card = 0

	def connect(self, cards=1, baseip=None): 
		libx3.xsp3_get_error_message.restype = ctypes.c_char_p

		# xsp3_config_init(1, 4096, baseIPaddress, basePort, baseMACaddress, nchan, createModule, modname, debug, card_index, do_init);
		self._path = libx3.xsp3_config_init(cards, -1, str(baseip), -1, "00.00.00.00.00.00", -1, 1, None, 1, 0, 0)
		# self._path = libx3.xsp3_config(1, 4096, "192.168.0.1", 30123, "02.00.00.00.00.00", 2, 1, None, 1, 0)
		if self._err(self._path):
			return

		self._scope = ScopeModule(module='xsp3_scope0')

	def reconnect(self, cards=1):
		libx3.xsp3_close(self._path)
		self.connect(cards=cards)

	def _err(self, ret):
		if ret == -1:
			logger.error('LibX3 Error: {msg}'.format(msg=libx3.xsp3_get_error_message()))
			return True

	def type(self):
		det = self.get()
		return det['generation']

	def get(self, prop=None):
		libx3.xsp3_get_generation.restype = ctypes.c_int
		gen = libx3.xsp3_get_generation(self._path, self._card)

		pbstr = libx3.xsp3_get_playback_nstreams(self._path, self._card)

		try:
			scope = ScopeModule(module='xsp3_scope0')
			det = scope.get_details()
		except:
			logger.info("Generation not ready")
			det = { "nstreams": -1 }
		# det = { 'nstreams': 6}

		resp = {
			'generation': gen,
			'label': self._types[gen],
			'pb_streams': pbstr,
			'channels': libx3.xsp3_get_num_chan(self._path),
			'cards': libx3.xsp3_get_num_cards(self._path),
			'scope_streams': det['nstreams'],
		}

		if prop in resp:
			return resp[prop]
		else:
			return resp


	def hist(self, start_x=None, chans=None, end_x=None, t=None):
		if start_x is None:
			start_x = 0

		if end_x is not None:
			size_x = end_x - start_x
		else:
			size_x = 4096
			end_x = 4096

		if chans is None:
			chans = libx3.xsp3_get_num_chan(self._path)

		if t is None:
			t = 1

		series = []
		for ch in range(chans):
			data = (ctypes.c_uint*size_x)()
			bptr = ctypes.cast(data, ctypes.POINTER(ctypes.c_uint))

			ret = libx3.xsp3_histogram_read_chan(self._path, bptr, ch, start_x, 0, 0, size_x, 1, 1)
			# print ch, ret
			if self._err(ret):
				continue

			scalars = (ctypes.c_uint*8)()
			sptr = ctypes.cast(scalars, ctypes.POINTER(ctypes.c_uint32))
			ret = libx3.xsp3_scaler_read(self._path, sptr, 0, ch, 0, 8, 1, 1)
			if self._err(ret):
				continue

			trig_b = TriggerB()
			ret = libx3.xsp3_get_trigger_b(self._path, ch, ctypes.byref(trig_b))
			if sptr[0] > 0:
				dt = 100.0*(sptr[3]*(trig_b.event_time+1) + sptr[1])/sptr[0]
			else:
				dt = 0

			ser = []
			cts = 0
			for x in range(start_x, min(end_x, 4096)):
				# print x
				# print bptr[x]
				ser.append(bptr[x])
				cts += bptr[x]

			series.append({
				'channel': ch,
				'data': ser,
				'counts': cts,
				'kcounts': (cts/1000.0),
				'dt': dt,
				'scalars': {
					'time': sptr[0],
					'resetticks': sptr[1],
					'resetcount': sptr[2],
					'allevent': sptr[3],
					'allgood': sptr[4],
				}
			})


		return series


	def hist_save(self, root, el='Fe55', bpkv=100):
		channels = self.hist()

		exp = ''
		counts = ''

		scale = 10*(100/int(bpkv))

		head = []
		headers = ['channel', 'counts', 'dt', 'time']
		for h in headers:
			row = h
			for i,c in enumerate(channels):
				if h == 'time':
					row += ','+str(c['scalars'][h]/80e6)
				else:
					row += ','+str(c[h])

				if not counts and i == 0:
					counts = c['kcounts']

				if not exp and i == 0:
						exp = c['scalars']['time']/80e6

			head.append(row)

		try:
			mod = DataModule(module='measure_res')
			data = mod.get_data(start_x=0,end_x=len(channels),start_y=0, end_y=8)
			for i,c in {0: ['centre',scale], 7: ['fwhm',1000]}.iteritems():
				row = c[0]
				for j in range(len(channels)):
					row += ','+str(data['data'][i][j]*c[1])

				head.append(row)

		except:
			pass

		csv = []
		size = len(channels[0]['data'])
		for i in range(size):
			row = str(round(i*scale,0))
			for c in channels:
				row += ','+str(c['data'][i])

			csv.append(row)

		file = '{time}_{el}_{rate:.0f}kcps_{exp:.0f}s.csv'.format(el=el, rate=counts/exp, exp=exp, time=time.strftime('%Y%m%d_%H%M%S'))
		if not os.path.exists(root+'/mca'):
			os.mkdir(root+'/mca')

		path = root+'/mca'
		with open(path+'/'+file, 'w') as mca:
			mca.write("\n".join(head)+"\n"+"\n".join(csv)+"\n")
		# print csv

		return path+'/'+file


if __name__ == '__main__':

#print libx3.xsp3_scope_get_module(0)
#print libx3.xsp3_scope_mod_get_ptr(libx3.xsp3_scope_get_module(0),0,0)

	# ptr = ctypes.POINTER(ctypes.c_uint)()
	# name = ctypes.c_char_p("xsp3_scope0")
	# head = ctypes.c_void_p()
	# dummy = ctypes.c_uint()


	# ret = libimg._os_link(ctypes.byref(name), ctypes.byref(head), ctypes.cast(ctypes.byref(ptr), ctypes.POINTER(ctypes.c_void_p)), ctypes.byref(dummy), ctypes.byref(dummy))

	# #print 'return', ret

	# #print ptr
	# #print ptr.contents
	# print 'inc', libx3.xsp3_scope_mod_get_inc(ptr)
	# print 'streams', libx3.xsp3_scope_mod_get_nstreams(ptr)
	# print 'chan', libx3.xsp3_scope_chan(ptr,0,1)

	# libx3.xsp3_scope_stream_name.restype = ctypes.c_char_p
	# print 'name', libx3.xsp3_scope_stream_name(ptr,0,1)

	# libx3.xsp3_scope_mod_get_ptr.restype = ctypes.POINTER(ctypes.c_uint)
	# data = libx3.xsp3_scope_mod_get_ptr(ptr,0,1)
	#print data.contents
	#print dir(data)

	# for i in range(2):
	#     print data[i*3]
		
	x3g = Xspress3Generation()
	x3g.connect()
	# print x3g.get()  
	x3g.hist_save('/media/sf_QD/xspress/remote/calibration/initial', 'Cu')
	
	# mod = ScopeModule(module='xsp3_scope0')
	# lims = mod.get_limits(0,0)

	# print lims

	# print mod.get_stream(0,0)

	