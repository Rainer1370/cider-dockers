# coding=utf-8 
from __future__ import division

import os
import glob
import json
import time
import re
import math
import gzip
import shutil
import threading
import tarfile
import csv
from datetime import datetime 

import logging
logger = logging.getLogger('Script')

from modules.datamodule import DataModule, ScopeModule

class XspressCommandList(object):

    def __init__(self, string=None):
        self._commands = []
        if string is not None:
            self._commands.append(string)


    def __iadd__(self, string):
        self._commands.append(string)
        return self

    def get(self):
        return '\n'.join(self._commands)

    def save(self, file):
        with open(file, 'w') as cmd:
            cmd.write(self.get())



def expose(func):
    func.exposed = True
    return func


class ThreadedCompressor(threading.Thread):

    def __init__(self, files=None, cwd=None, queue=None):
        super(ThreadedCompressor, self).__init__()

        self._files = files
        self._cwd = cwd
        self._queue = queue

    def run(self):
        for i,f in enumerate(self._files):
            start = time.time()
            infn = '{cwd}/playback/{file}'.format(cwd=self._cwd, file=f['file'])
            outfn = '{cwd}/playback/compressed/{file}'.format(cwd=self._cwd, file=f['file'].replace('.d16', '.gz'))

            if os.path.exists(outfn):
                continue

            logger.info('Compressing - {file}'.format(file=f['file']))
            self._queue.put('status: Compressing - {file}\n'.format(file=f['file']))

            with open(infn, 'rb') as f_in, gzip.open(outfn, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)

            took = time.time() - start
            logger.info('Compressed - {file} {fn}/{total} took {time}s\n'.format(file=f['file'], fn=i+1, total=len(files), time=took))
            self._queue.put('status: Compressed - {file} {fn}/{total} took {time}s\n'.format(file=f['file'], fn=i+1, total=len(files), time=took))



class XspressConfiguration(object):
    _baseip = None
    _cards = 1
    _carrier = False

    _callables = []
    _config = {}
    _last_playback = None

    _reset_list = []
    _reset_extra = []

    _search_iterate = None
    _search_thresh = None
    _reset_iterations = None

    _generation = None

    # Boot time offset / gain
    _last_offset = 32768
    _last_gain = 0
    _gain_reduction = 0

    _width_lowe = None

    def __init__(self, cmd_q=None, reply_q=None, server=None, cache=None):
        self._cmd_q = cmd_q
        self._reply_q = reply_q
        self._server = server
        self._cache = cache
        self._dir = None

        self._gains.reverse()

        self._cache['temps'] = { 'adc': [[], []], 'fpga': [[], []] }

        self.register_callback('Fitted posn', self._reply_fwhm)

        self.register_callback('# Card=0', self._parse_temps)
        self.register_callback('	', self._parse_temps2)
        self.register_timed_callback(self.get_temps)

        self._restore()
        # self.config()

    def get_methods(self):
        methods = []
        for m in dir(self):
            method = getattr(self, m)
            if hasattr(method, 'exposed'):
                if method.exposed == True:
                    methods.append(m)

        return methods


    def set_baseip(self, baseip):
        self._baseip = baseip

    def set_carrier(self, carrier):
        self._carrier = carrier


    def set_generation(self, generation):
        self._generation = generation


    def get_cards(self):
        return self.conf('cards', 1)

    # Server interaction
    def execute(self, command):
        # print 'cmd', command
        if self._cmd_q is not None:
            self._cmd_q.put(command+'\n')

    def reply(self, message):
        if self._reply_q is not None:
            self._reply_q.put(message+'\n')


    def register_callback_once(self, event, func):
        if self._server is not None:
            self._server.register_callback_once(event, func)

    def register_callback(self, event, func):
        if self._server is not None:
            self._server.register_callback(event, func)

    def register_timed_callback(self, func):
        if self._server is not None:
            self._server.register_timed_callback(func)


    # Save / restore config
    def _save(self):
        # self._ensure('config')
        with open(self._server.cwd()+'/config.json', 'w') as config:
            config.write(json.dumps(self._config, sort_keys=True, indent=4))

    def _restore(self):
        logger.info('Restoring Config {dir}'.format(dir=self._server.cwd()))
        if os.path.isfile(self._server.cwd()+'/config.json'):
            with open(self._server.cwd()+'/config.json') as config:
                self._config = json.loads(config.read())
        else:
            self._config = { 'channels': 1, 'element': 'Fe55', 'first_ch': 1, 'last_ch': 1, 'cards': 1, 'bpkv': 100 }

    def get_config(self):
        return self._config


    # def cwd(self):
    #     if self._dir:
    #         return self.server.cwd()
    #     else:
    #         return self.server.cwd()


    # Return current state of calibration
    def state(self):
        pass


    # Return configured value or default
    def conf(self, key, default):
        if key in self._config:
            return self._config[key]
        else:
            return default

    def add_conf(self, key, value, execute=False):
        if key == 'cards':
            value = int(value)

        self._config[key] = value
        self._save()
        self.config(save=True)

        if key == 'cards':
            for f in glob.glob('/dev/shm/xsp3_*'):
                os.unlink(f)
            self.config_maybe_playback()
            time.sleep(5)
            self._generation.reconnect(self.get_cards())

        if execute:
            self.execute(value)



    def set_channels(self, channels=1):
        self.add_conf('channels', channels)

    def get_channels(self):
        return self.conf('channels', 1)


    def available_set(self):
        return ['cards', 'channels', 'first_ch', 'last_ch', 'element', 'laststep', 'bpkv', 'scope_streams', 'serial']

    def check_save(self, message):
        cmds = {
            'reset-detector': ['xspress3 set-reset-det', '\d -?\d'],
            'reset-correct': ['xspress3 set-reset-corr', '\d -?\d'],
            'trigger-b': ['xspress3 set-trigger-b', '\d -?\d'],
            'ringing': ['xspress3 set-ringing', '\d -?\d'],
            'servo': ['xspress3 set-servo', '\d -?\d'],
            'servo2': ['xspress3 set-servo2', '\d -?\d'],
            'format-run': ['xspress3 format-run', '\d -?\d'],
            'chan-cont': ['xspress3 set-chan-cont', '\d -?\d'],
            'scaling': ['xspress3 set-scaling', '\d -?\d'],
            'glitch': ['xspress3 set-glitch', '\d -?\d'],
            'glitch-stretch': ['xspress3 set-glitch-stretch', '\d -?\d'],
            'event-xtk': ['xspress3 xspress3 set-xtk-corr', '\d -?\d'],
            'global-reset': ['xspress3 xspress3 set-glob-rst-gen', '\d -?\d'],
            'set-timing': ['xspress3 xspress3 set-timing', '\d -?\d'],
        }
        messages = message.split("\n")
        for m in messages:
            if m:
                if '?' in m:
                    continue

                for key,cmd in cmds.iteritems():
                    if m.startswith(cmd[0]):
                        cur = self.conf(key, '')
                        lines = cur.split("\n")
                        new = []
                        found = None
                        for i,l in enumerate(lines):
                            if l:
                                mat = re.match(cmd[0]+' '+cmd[1],m)
                                if mat:
                                    if mat.group(0) in l:
                                        self.reply('status: Replacing "'+l+' with "'+m+'"')
                                        logger.debug('Replacing {l} with {m}'.format(l=l, m=m))
                                        lines[i] = m
                                        found = True

                        if found is None:
                            self.reply('status: Adding '+m)
                            logger.debug('Adding {m}'.format(m=m))
                            new.append(m)

                        if len(new):
                            new.append('')

                        lines = filter(None, lines)

                        self.add_conf(key,"\n".join(lines+new))

        if 'chan-cont' in message and self._playback_args:
            self.pb_chan_cont()


    # -------------------------------------------------------------------------
    # Try to run ~config step wise
    def available(self):
        return ['reset-detector', 
                'reset-correct',
                'trigger-b',
                'trigger-c',
                'ringing',
                'servo',
                'servo2',
                'scaling',
                'format-run',
                'chan-cont',
                'glitch',
                'glitch-stretch',
                'adc-mux',
                'dtc',
                'adc-gain',
                'adc-offset',
                'rst-xtk',
                'event-xtk',
                'event-xtk-map',
                'global-reset',
                'set-timing',
                'set-term',
                'set-sync',
                'setup-clocks',
                ]

    @expose
    def reset(self, *arg, **kwargs):
        self._config = { 'channels': self._config['channels'], 'first_ch': 1, 'last_ch': self._config['channels'], 'cards': self._config['cards'], 'bpkv': 100 }
        self._save()

        for d in ['events','event_tail','reset_tail','settings','tmp']:
            dd = self._server.cwd()+'/'+d
            if os.path.exists(dd):
                shutil.rmtree(dd)

        self.config()


    @expose
    def config(self, disable=[], **kwargs):
        logger.info('Loading config')
        cmds =   XspressCommandList()
        cmds += "xspress3 config {cards} 1024*16 0 debug baseIP '{baseip}'".format(cards=self.conf('cards', 1), baseip=self._baseip)
        cmds += 'xspress3 set-run-mode 0 scope-mode'
        cmds += 'xspress3 set-timing 0 -1 ttl-veto'
        cmds += 'xspress3 set-timing 0 0 itfg'
        cmds += self.conf('set-timing', '')
        cmds += self.conf('set-sync', '')

        if not 'setup-clocks' in disable and not self._carrier:
            # logger.info('Setup clocks - Generation: {gen}'.format(gen=self._generation.get('generation')))
            if self._generation.get('generation') == 3:
                if self.conf('cards', 1) == 1:
                    cmds += self.conf('setup-clocks', 'xspress3 setup-clocks 0 -1 adc-lmk61e2 no-dither ts-sync-run')
                else:
                    cmds += self.conf('setup-clocks', 'xspress3 setup-clocks 0 -1 mp-lmk61e2 no-dither ts-sync-run')
            else:
                cmds += self.conf('setup-clocks', 'xspress3 setup-clocks 0 -1 no-dither')

        cmds += 'close-all'

        if not 'setup-chan-cont' in disable:
            cmds += self.conf('adc-mux', '')
            cmds += self.conf('chan-cont', 'xspress3 set-chan-cont 0 -1 shift-eng 2')

        # Reset Detector
        cmds += self.conf('reset-detector', 'xspress3 set-reset-det 0 -1 sep 3 diff-thres -2550 data-delay 45 sum2 diff -1000 hold-off 10')
        cmds += self.conf('reset-correct', 'xspress3 set-reset-corr 0 -1 65 extend 100')

        # Glitch Detector
        cmds += self.conf('glitch', 'xspress3 set-glitch 0 -1')
        cmds += self.conf('glitch-stretch', '')

        # Trigger b / c
        cmds += self.conf('trigger-b', 'xspress3 set-trigger-b 0 -1 51 26 75 3 3 66 6 3 0 3 ave2 enb-cfd enb-otd end-div-2')
        cmds += self.conf('trigger-c', 'xspress3 set-trigger-c 0 -1 16 8 16 6 5 10 ave8')

        # Ringing
        # Fix me!
        cmds += self.conf('ringing', 'xspress3 set-ringing 0 -1 0 0 0 0')

        # Servo
        cmds += self.conf('servo', 'xspress3 set-servo 0 -1 div-64k stretch 32 pre-gap 15')
        cmds += self.conf('servo2', 'xspress3 set-servo2 0 -1 otd-servo')

        if 'servo' in disable:
            cmds += 'xspress3 set-servo 0 -1'

        # cmds += ''


        for ch in range(self.conf('channels', 1)):
            if os.path.isfile(self._server.cwd()+'/event_tail/ch_{0:02d}.dat'.format(ch)):
                cmds += 'xspress3 load-event-tail 0 {0} binary from-local-file "event_tail/ch_{0:02d}.dat"'.format(ch)
                cmds += 'xspress3 load-servo-tail 0 {0} 0 binary from-local-file "event_tail/servo_ch_{0:02d}.dat"'.format(ch)
                cmds += 'xspress3 load-event-lead 0 {0} binary from-local-file "event_tail/lead_ch_{0:02d}.dat"'.format(ch)

            if os.path.isfile(self._server.cwd()+'/event_tail/xtk_xtk_{0:02d}.dat'.format(ch)):
                cmds += 'xspress3 load-xtk-shape 0 {0} binary from-local-file "event_tail/xtk_xtk_{0:02d}.dat"'.format(ch)

            if os.path.isfile(self._server.cwd()+'/event_tail/xtk_xtk_map{0:02d}.dat'.format(ch)):
                cmds += 'xspress3 load-xtk-map 0 {0} binary from-local-file "event_tail/xtk_xtk_map{0:02d}.dat"'.format(ch)


        if not 'gain' in disable:
            cmds += self.conf('scaling', 'xspress3 set-scaling 0 0 1.0')


        cmds += self.conf('dtc', '')

        cmds += self.conf('adc-gain', '')
        cmds += self.conf('adc-offset', '')
        cmds += self.conf('set-term', '')

        cmds += self.conf('rst-xtk', '')
        
        cmds += self.conf('event-xtk', '')
        cmds += self.conf('event-xtk-map', '')
        cmds += self.conf('global-reset', '')

        cmds += self.conf('format-run', 'xspress3 format-run 0 -1 aux1-none')
        cmds += 'set-func "xsp_path" "xspress3 open-mca 0"'
        cmds += 'set-func "scp_path" "xspress3 scope open 0"'
        cmds += 'set-func "scal_path" "xspress3 open-scalers 0"'

        cmds += 'set-func "ny" "unif-get-ny %xsp_path"'


        if 'save' in kwargs:
            cmds.save(self._server.cwd()+'/config.cmd')

        else:
            # self._last_playback = None
            self._playback_args = None
            self.execute(cmds.get())


    def config_maybe_playback(self, disable=[]):
        if self._playback_args:
            self.load_playback(disable=disable)
        else:
            self.config(disable=disable)


    @expose
    def scope(self, **kwargs):
        logger.info('Running Scope Mode')

        if self._generation.get('generation') == 3:
            ret = '* 400'

        elif self._generation.get('generation') == 2:
            ret = '* 0'

        else:
            ret = '* 4022'
            

        if 'callback' in kwargs:
            cb = kwargs['callback']
        else:
            cb = self._scope_finished

        self.register_callback_once(ret, cb)
        self.execute('xspress3 start 0 read')

    def _scope_finished(self, *args, **kwargs):
        self.reply('Scope Finished')


    def load_playback(self, disable=[]):
        file = self._playback_args[0]
        args = self._playback_args

        fn = '{0}/playback/{1}'.format(self._server.cwd(), file)
        logger.info('Trying to load {f}'.format(f=fn))
        if not os.path.isfile(fn):
            self.reply('No such playback file')
            return

        self.config(disable=['setup-clocks', 'setup-chan-cont']+disable)

        self._playback_args = args

        s0 = 0
        if len(self._playback_args) > 1:
            s0 = self._playback_args[1]

        s1 = 0
        if len(self._playback_args) > 2:
            s1 = self._playback_args[2]


        cmds  = XspressCommandList()
        if self._generation.get('generation') == 3:
            streams = 16
            cmds += 'xspress3 playback load-x3 0 -1 "{file}" 0 1 2 3 4 5 6 7 8 9 streams {streams} xspress4-dig glob-reset'.format(file=fn, streams=streams)
        elif self._generation.get('generation') == 2:
            streams = int(round(os.path.getsize(fn)/134063320,0))
            if streams == 0:
                streams = 1
            cmds += 'xspress3 playback load-x3 0 -1 "{file}" {s0} {s1} streams {streams} enb2chan'.format(file=fn, s0=s0, s1=s1, streams=streams)
        else:
            cmds += 'xspress3 playback load-x3 0 -1 "{file}" {s0} {s1}'.format(file=fn, s0=s0, s1=s1)

        self.pb_chan_cont(cmds)


    def pb_chan_cont(self, cmds=None):
        if cmds is None:
            cmds  = XspressCommandList()

        cc = self.conf('chan-cont', None)
        cc_opts = {}
        if cc:
            ccs = cc.split("\n")
            for c in ccs:
                mat = re.match('xspress3 set-chan-cont 0 (-?\d)', c)
                if mat:
                    cmd = re.sub('xspress3 set-chan-cont 0 (-?\d)', '', c)
                    cc_opts[int(mat.group(1))] = cmd

        if len(self._playback_args) > 3:
            for ch in self._playback_args[3]:
                opts = ''
                if ch['channel'] in cc_opts or -1 in cc_opts:
                        if ch['channel'] in cc_opts:
                            opts = cc_opts[ch['channel']]
                        else:
                            opts = cc_opts[-1]

                if self._generation.get('generation') == 2 or self._generation.get('generation') == 3:
                    cmds += 'xspress3 set-chan-cont 0 {ch} pb-chan {opts}'.format(ch=ch['channel'], opts=opts)
                else:
                    cmds += 'xspress3 set-chan-cont 0 {ch} pb{pb} {opts}'.format(ch=ch['channel'], pb=ch['stream'], opts=opts)
        else:
            opts = ''
            if -1 in cc_opts:
                opts = cc_opts[-1]

            if self._generation.get('generation') == 2 or self._generation.get('generation') == 3:
                cmds += 'xspress3 set-chan-cont 0 -1 pb-chan {opts}'.format(opts=opts)
            else:
                cmds += 'xspress3 set-chan-cont 0 -1 pb0 {opts}'.format(opts=opts)

        self.execute(cmds.get())


    @expose
    def playback(self, *args, **kwargs):
        # print 'pb', args, len(kwargs['args']['args'])
        if 'args' in kwargs:
            if len(kwargs['args']['args']) == 0:
                self.reply('No playback file specified')
                return
        else:
            self.reply('No playback file specified')
            return

        args = kwargs['args']['args']

        logger.debug('Playback args {a}'.format(a=args))
        self._playback_args = args
        self.load_playback()


    @expose
    def save_playback(self, *args, **kwargs):
        logger.info('Saving playback data')
        self._ensure('playback')
        self.csw(callback=self._pbs_start, time=1)

    def _pbs_start(self, *args, **kwargs):
        self.reply('status: Collecting data')
        self.register_callback_once('* 0', self._pbs_finished)

    def _pbfile(self, *args, **kwargs):
        pbddir = kwargs['cwd']+'/playback'
        base = '{pbd}/{chs}_{el}_{ctr}_pass{pn}'.format(
            pbd=pbddir,
            chs=kwargs['chlabel'],
            el=kwargs['el'],
            ctr=str(kwargs['cps'])+'kHz',
            pn=kwargs['pn']
        )

        if os.path.exists(base+'.d16'):
            mn = 0
            for f in os.listdir(pbddir):
                m = re.match('^'+base+'_(\d+).d16$', pbddir+'/'+f)
                if m:
                    nn = int(m.group(1))
                    if nn > mn:
                        mn = nn

            return '{base}_{num}.d16'.format(base=base, num=mn+1)

        else:
            return base+'.d16'


    def _pbs_finished(self, *args, **kwargs):
        # mod = DataModule(module='xsp3_sys0_chan0')
        # dat = mod.get_data()
        # cps = int(round(sum(dat['data'][0])/1000,0))

        h = self._generation.hist()
        h = h[0]

        cps = int(round(sum(h['data'])/1000,0))

        cmds = XspressCommandList()
        cmds += 'set-func "nx" "unif-get-nx %scp_path"'

        chs = self.conf('channels', 1)

        if self._generation.get('generation') == 3:
            maxch = 10
        else:
            maxch = 6

        reps = int(math.floor(((chs - 1) / maxch))) + 1
        passes = 1

        

        for i in range(reps):
            offset = i*maxch
            # Configure scope mode to only capture ADC data
            # -- TODO: Deal with multiple cards

            # X4
            if self._generation.get('generation') == 3:
                cmds += 'xspress3 scope setup-inp 0 sync'


            # Mini
            elif self._generation.get('generation') == 2:
                cmds += 'xspress3 scope set-options 0 -1 set-streams {strs}'.format(strs=max(chs, 2))
                cmds += 'xspress3 scope x3m-setup0-4 0 -1 0 {ch} inp'.format(ch=offset)
                if offset+1 < chs:
                    cmds += 'xspress3 scope x3m-setup5 0 0 {ch} inp'.format(ch=offset+1)

            # Owt else
            else:
                cmds += 'xspress3 scope setup0 0 -1 {ch} inp'.format(ch=offset)
                if offset+1 < chs:
                    cmds += 'xspress3 scope setup123 0 -1 1 {ch} inp'.format(ch=offset+1)
                if offset+2 < chs:
                    cmds += 'xspress3 scope setup123 0 -1 2 {ch} inp'.format(ch=offset+2)
                if offset+3 < chs:
                    cmds += 'xspress3 scope setup123 0 -1 3 {ch} inp'.format(ch=offset+3)
                if offset+4 < chs:
                    cmds += 'xspress3 scope setup45  0 -1 4 {ch} inp'.format(ch=offset+4)
                if offset+5 < chs:
                    cmds += 'xspress3 scope setup45  0 -1 5 {ch} inp'.format(ch=offset+5)


            if self._generation.get('generation') == 3:
                streams = 16
            else:
                streams = min(chs - offset, 6)

            chlabel = 'Ch{start}-{end}'.format(start=offset+1, end=min(offset+maxch,chs)) if chs > 1 else 'Ch1'
            el = self.conf('element', 'Cu')

            for p in range(passes):
                file = self._pbfile(
                    cwd=self._server.cwd(), 
                    chlabel=chlabel,
                    el=el,
                    cps=cps,
                    pn=p)

                cmds += 'xspress3 start 0 read'
                # x y t, width, height, timeframes | y = 1 if digital is stream 0
                cmds += 'read 0 0 0 %nx {streams} 1 from %scp_path raw to-local-file "{file}"'.format(
                    streams=streams,
                    file=file
                )

        self.register_callback_once('Reading image', self._reply_pbsaved)

        # print cmds.get()
        self.execute(cmds.get())

    def _reply_pbsaved(self, *args, **kwargs):
        logger.info('Playback data saved')
        self.reply('status: Playback Data Saved')


    def list_playback(self, *args, **kwargs):
        path = self._server.cwd()+'/playback'
        if not os.path.exists(path):
            return []

        files = []
        for f in os.listdir(path):
            if os.path.isfile(os.path.join(path,f)):
                strs = int(round(os.path.getsize(os.path.join(path,f))/134063320,0))
                if strs == 0:
                    strs = 1

                files.append({
                    'file': f, 
                    'title': f+' ('+str(strs)+'str)', 
                    'streams': strs 
                })


        return files


    def compress(self):
        self._ensure('playback/compressed')
        self._compressor = ThreadedCompressor(files=self.list_playback(), cwd=self._server.cwd(), queue=self._reply_q)
        self._compressor.setDaemon(True)
        self._compressor.start()


    def download(self, file):
        outfn = '{cwd}/playback/{file}'.format(cwd=self._server.cwd(), file=file)
        if os.path.exists(outfn):
            return outfn
        
    def download_all(self):
        self._ensure('playback/compressed')
        name = 'all.tar.gz'
        pdir = '{cwd}/playback'.format(cwd=self._server.cwd())
        out = '{cwd}/playback/compressed/{name}'.format(cwd=self._server.cwd(), name=name)
        with tarfile.open(out, "w:") as tar:
            tar.add(pdir, arcname=os.path.basename(pdir), exclude=self._exclude_compressed)

        return { 'file': out, 'name': name }

    def _exclude_compressed(self, file):
        if 'compressed' in file:
            return True
        else:
            return False


    def download_config(self):
        out = '{cwd}/../{name}.tar.gz'.format(cwd=self._server.cwd(), name=os.path.basename(self._server.cwd()))
        with tarfile.open(out, "w:gz") as tar:
            # , 
            tar.add(self._server.cwd(), arcname=os.path.basename(self._server.cwd()), exclude=self._tar_exclude)

        return { 'file': out, 'name': self._server.cwd().replace(self._server._basewd+'/', '')+'.tar.gz' }


    def _tar_exclude(self, file):
        if 'playback' in file:
            return True
        else:
            return False


    def list_mcas(self, *args, **kwargs):
        path = self._server.cwd()+'/mca'
        if not os.path.exists(path):
            return []

        mcas = []
        for f in os.listdir(path):
            if os.path.isfile(os.path.join(path,f)):
                with open(os.path.join(path,f), 'rb') as csvfile:
                    reader = csv.reader(csvfile, delimiter=',')

                    head = []
                    head_names = []

                    data = []
                    for i,row in enumerate(reader):
                        if i < 6:
                            head.append(map(float, row[1:]))
                            head_names.append(row[0])
                        else:
                            data.append(map(int, row[1:]))

                    head = map(list, zip(*head))
                    data = map(list, zip(*data))

                    mca_data = []
                    for i,c in enumerate(data):
                        row = { 'data': c }

                        for j,h in enumerate(head[i]):
                            row[head_names[j]] = h

                        mca_data.append(row)

                    datestr, time, el, rate, exp = f.replace('.csv', '').split('_')
                    dt = datetime.strptime(datestr+time, '%Y%m%d%H%M%S')

                    mcas.append({
                        'timestamp': dt.isoformat(),
                        'element': el,
                        'rate': rate.replace('kcps', ''),
                        'exposure': exp.replace('s', ''),
                        'file': f, 
                        'mcas': mca_data,
                    })

        return mcas


    @expose
    def csw(self, **kwargs):
        logger.info('Starting acq')
        if not 'time' in kwargs:
            time = self._get_script_arg(kwargs, 0, '10')
        else:
            time = kwargs['time']

        cb = kwargs['callback'] if 'callback' in kwargs else self._csw_start
        self.register_callback_once('* 0', cb)
        self.execute('clear %xsp_path\nxspress3 hist collect 0 {0}'.format(time))

    def _csw_start(self, *args, **kwargs):
        self.reply('status: Starting Acquisition')
        self.register_callback_once('* 0', self._csw_finished)

    def _csw_finished(self, *args, **kwargs):
        self.reply('status: Acquisition Finished')
        logger.info('Acq finished')



    @expose
    def csw_nb(self, **kwargs):
        logger.info('Starting acq')
        time = self._get_script_arg(kwargs, 0, 10)
        frames = self._get_script_arg(kwargs, 1, 1)

        self.register_callback_once('* 0', self._csw_check)

        cmds  = XspressCommandList()
        cmds += 'clear %xsp_path'
        cmds += 'xspress3 itfg setup 0 0 {frames} {time}'.format(frames=frames, time=time)
        cmds += 'xspress3 hist start 0'

        self.execute(cmds.get())


    def _csw_check(self, **kwargs):
        self.register_callback_once('Timing Status A', self._parse_csw_check)
        self.execute('xspress3 itfg status 0 0')

    def _parse_csw_check(self, **kwargs):
        result = re.search('Timing Status A = 0x\d+ => frame = (\d+), running=(\d+), counting=\d+, paused=\d+, finished=(\d+)', kwargs['msg'])
        if int(result.group(3)) > 0 or int(result.group(2)) == 0:
            logger.info('Acq finished')
            self.reply('status: Acquisition Finished')
        else:
            time.sleep(2)
            self._csw_check()


    @expose
    def stop(self, **kwargs):
        self.execute('xspress3 hist stop 0')



    def _get_first_last_ch(self):
        first = self.conf('first_ch', 1) - 1
        last = self.conf('last_ch', self.conf('channels', 1))

        return [first, last-1]


    # -------------------------------------------------------------------------
    # Calibration
    def _ensure(self, dir=None):
        path = self._server.cwd()+'/'+dir
        if not os.path.exists(path):
            os.mkdir(path)


    @expose
    def configure_reset_detector(self, *args, **kwargs):
        self.execute('xspress3 calib measure-resets 0 persist "rst_per" average "rst_ave" stop-start "stop_start" stop-stretch 35 reset-only reset-time "rst_time" stop-start-scatter "stop_start" src 0')


    @expose
    def measure_reset(self, *args, **kwargs):
        self.execute('xspress3 calib measure-resets2 0 persist "rst_per" average "rst_ave" stop-start "stop_start" stop-stretch 200 reset-only reset-time "rst_time" stop-start-scatter "stop_start" pre 200 post 800 align-start')


    @expose
    def measure_trigger_threshold(self, *args, **kwargs):
        logger.info('Measuring trigger threshold')
        self._ensure('tmp')

        tol = self._get_script_arg(kwargs, 0, 40)
        self._width_lowe = self._get_script_arg(kwargs, 1, None)

        ign = 'ignore-others' if self._get_script_arg(kwargs, 2, 0) else ''
        first, last = self._get_first_last_ch()

        self._thresh_tol = tol
        self._thresh_ign = ign

        self._thresh_iter = first
        self._thresh_step = 0
        self.iter_thresh()
        return

        cmds  = XspressCommandList()
        for i in range(first, last+1):
            cmds += 'xspress3 calib hist-diffs 0 trig-b-hw trig-c-hw event-tol {tol:.1f} first {first} last {last} {ign}'.format(first=i, last=i, tol=float(tol), ign=ign)
            cmds += 'xspress3 calib adjust-trigger-thres 0 first-chan {first} last-chan {last}'.format(first=i, last=i)

        cmds += 'xspress3 trigger-b save 0 "tmp/trigger3b.cmd"'
        cmds += 'xspress3 trigger-c save 0 "tmp/trigger3c.cmd"'

        self.register_callback_once('Arm-B', self._save_triggers)
        self.execute(cmds.get())


    def iter_thresh(self, *args, **kwargs):
        first, last = self._get_first_last_ch()

        # logger.debug("iter_thresh: it: {iter} st: {step} last: {ls}".format(iter=self._thresh_iter, step=self._thresh_step, ls=last))

        cmds  = XspressCommandList()
        if self._thresh_iter <= last:
            self.register_callback_once('* 0', self.iter_thresh)
            if self._thresh_step == 0:
                cmds += 'xspress3 calib hist-diffs 0 trig-b-hw trig-c-hw event-tol {tol:.1f} first {first} last {last} {ign}'.format(first=self._thresh_iter, last=self._thresh_iter, tol=float(self._thresh_tol), ign=self._thresh_ign)
                self._thresh_step += 1
            else:
                cmds += 'xspress3 calib adjust-trigger-thres 0 first-chan {first} last-chan {last}'.format(first=self._thresh_iter, last=self._thresh_iter)
                self._thresh_step = 0
                self._thresh_iter += 1

        else:
            if self._thresh_step == 0:
                self.register_callback_once('* 0', self.iter_thresh)
                cmds += 'xspress3 trigger-b save 0 "tmp/trigger3b.cmd"'
                self._thresh_step = 1

            else:
                self.register_callback_once('* 0', self._save_triggers)
                cmds += 'xspress3 trigger-c save 0 "tmp/trigger3c.cmd"'

        # logger.debug(cmds.get())

        self.execute(cmds.get())


    def _save_triggers(self, *args, **kwargs):
        triggers = { 'trigger-b': 'tmp/trigger3b.cmd', 'trigger-c': 'tmp/trigger3c.cmd' }

        for key,f in triggers.iteritems():
            fn = self._server.cwd()+'/'+f
            if os.path.isfile(fn):
                with open(fn) as fi:
                    self.add_conf(key, fi.read())


        rfn = '{root}/tmp/set_ringing.cmd'.format(root=self._server.cwd())
        if os.path.isfile(rfn):
            with open(rfn) as fi:
                self.merge_conf('ringing', 'xspress3 set-ringing \d -?\d', fi.read())

        if self._width_lowe:
            logger.info('Low Energy - Increasing Sensitivity')
            # xspress3 set-trigger-b 0 0 51 26 75 3 3 68 9 5 0 2 ave2 enb-cfd enb-otd end-div-
            old_trigb = self.conf('trigger-b', None)

            if old_trigb:
                sep = int(self._width_lowe) + 8
                new_trigb = re.sub(r'trigger-b (\d+ \d+ \d+ \d+ \d+) \d+ \d+', r'trigger-b \1 {sep} {sep}'.format(sep=sep), old_trigb, re.MULTILINE)
                new_trigb = re.sub(r'ave(\d+)', r'ave8', new_trigb, re.MULTILINE)

                self.add_conf('trigger-b', new_trigb)
                self._thresh_exec_total = len(filter(None, new_trigb.split('\n'))) - 1
                self._thresh_exec_count = 0
                self.register_callback_once('* 0', self._exec_increase_sep)
                self._width_lowe = None
                self.execute(new_trigb)
                return

        logger.info('Triggers saved')
        self.reply('status: Triggers Saved')


    def _exec_increase_sep(self, *args, **kwargs):
        # logger.debug("sep_count: {ct} {tot}".format(ct=self._thresh_exec_count, tot=self._thresh_exec_total))

        if self._thresh_exec_count < self._thresh_exec_total:
            self.register_callback_once('* 0', self._exec_increase_sep)
            self._thresh_exec_count += 1

        else:
            logger.info("Re-measuring trigger thresh")
            self.measure_trigger_threshold()
        


    @expose
    def measure_event_timing(self, *args, **kwargs):
        logger.info('Measuring event timing')
        self._ensure('tmp')

        first, last = self._get_first_last_ch()

        minev = self._get_script_arg(kwargs, 0, '90')
        maxev = self._get_script_arg(kwargs, 1, '800')

        self.register_callback_once('Found ringing', self._notify_et_finished)

        cmds  = XspressCommandList()
        cmds += 'xspress3 calib measure-trigger-b 0 average "trig_b_ave" min-event {minev} max-event {maxev} auto-k-alpha three-phase persist "trig_b_per" num-pass 1 pre 200 first {first} last {last}'.format(first=first, last=last, minev=minev, maxev=maxev)
        cmds += 'xspress3 calib adjust-trigger-b-timing 0 "trig_b_ave_phase3" "trig_b_timing" sig-last-thres 0.90 fit-ramp 150 vortex first {0} last {1}'.format(first, last)
        cmds += 'xspress3 calib adjust-for-ringing 0 "trig_b_ave_phase3" "ringing" first {0} last {1} filter "tmp/set_ringing.cmd"'.format(first, last)
        cmds += 'xspress3 trigger-b save 0 "tmp/trigger3b.cmd"'
        cmds += 'xspress3 trigger-c save 0 "tmp/trigger3c.cmd"'

        self.execute(cmds.get())


    def _notify_et_finished(self, *args, **kwargs):
        logger.info('Measure event timing finished')
        self.reply('status: Measure Event Timing Finished')
        self._save_triggers()


    def _get_script_arg(self, kwargs, aid, default):
        if 'args' in kwargs:
            args = kwargs['args']
            if 'args' in args:
                if len(args['args']) > aid:
                    return args['args'][aid]

        return default


    @expose     
    def measure_event_shape(self, *args, **kwargs):
        logger.info('Measuring event shape')
        self._ensure('tmp')
        self._ensure('event_tail')
        self._ensure('events')

        # first = 0
        # last = self.conf('channels', 1) - 1
        first, last = self._get_first_last_ch()

        el = self._get_script_arg(kwargs, 0, 'Cu')
        minev = self._get_script_arg(kwargs, 1, '90')
        maxev = self._get_script_arg(kwargs, 2, '800')

        cmds  = XspressCommandList()

        cmds += 'xspress3 set-servo 0 -1'
        # cmds += 'element="{0}"'.format(el)
        cmds += 'xspress3 calib measure-trigger-b 0 pre 400 post 1500  average "ev_shape_ave"  min-event {minev}  max-event {maxev} auto-k-alpha three-phase  num-pass 1 first {first} last {last} persist "ev_per"  num-pass 1'.format(first=first, last=last, minev=minev, maxev=maxev)
        cmds += 'xspress3 calib calc-event-tail 0 "ev_shape_ave_phase3" "event_tail/ch" "event_tail/servo_ch" "event_tail/lead_ch" fit-ramp 1200 first {0} last {1}'.format(first, last)

        # for ch in range(self.conf('channels', 1)):
        #     cmds += 'set-func "mname" "printf \'ev_shape_ave_phase3_{0:02d}\'"'.format(ch)
        #     cmds += 'set-func "mpath" "module open %mname header"'
        #     cmds += 'set-func "nx" "unif-get-nx %mpath"'
        #     cmds += 'set-func "ny" "unif-get-ny %mpath"'
        #     cmds += 'read 0 0 0 %nx %ny 1 from %mpath to-local-file "events/"+element+%mname+".asc" asc-col'
        #     cmds += 'close %mpath'

        # self.register_callback_once('Writing ASCII col', self._event_shape_finished)
        self.register_callback_once('* 0', self._es_start)
        self.execute(cmds.get())

    def _es_start(self, *args, **kwargs):
        self.register_callback_once('* 0', self._es_tb)

    def _es_tb(self, *args, **kwargs):
        self.register_callback_once('* 0', self._event_shape_finished)

    def _event_shape_finished(self, *args, **kwargs):
        logger.info('Measure event shape finished')
        self.reply('status: Measure Event Shape Finished')


    @expose
    def measure_reset_tail(self, *args, **kwargs):
        logger.info('Measuring reset tail')
        self._ensure('tmp')
        self._ensure('reset_tail')

        delay = 15

        if 'delay' in kwargs:
            delay = kwargs['delay']

        if 'sigma' in kwargs:
            sigma = kwargs['sigma']

        if 'args' in kwargs:
            args = kwargs['args']
            if 'args' in args:
                self._reset_iterations = 0

                if len(args['args']) > 0:
                    delay = int(args['args'][0])

                if len(args['args']) > 1:
                    self._search_iterate = int(args['args'][1])

                if len(args['args']) > 2:
                    self._search_thresh = int(args['args'][2])

                if len(args['args']) > 3:
                    sigma = float(args['args'][3])

        self._last_search_delay = delay
        self._last_sigma = sigma

        self.register_callback('Ignoring reset', self._cache_resets)
        self.register_callback('Enabling Scope mode, chans=0..4, pass = ', self._update_reset_status)
        self._reset_list = []

        np = 1 if self._playback_args else 9
        first, last = self._get_first_last_ch()

        self.register_callback_once('Channel {first}, sigma approx'.format(first=first), self._analyse_resets)
        self.execute('xspress3 calib measure-reset-tail 0 scale-sigma {sigma:.1f} average "tail_ave" rise-time 9 event-thres 60 sum2 search-delay {delay} files "reset_tail/chan_" script "tmp/resets.cmd" post 1168 fit-ramp 1000 num-pass {np} first {first} last {last} files "reset_tail/chan" script "tmp/resets.cmd" debug-trig "debug_trig" persist "tail_per" diffs'.format(delay=delay, np=np, first=first, last=last, sigma=self._last_sigma))


    def _update_reset_status(self, *args, **kwargs):
        result = re.search('Enabling Scope mode, chans=0..4, pass = (\d+) Phase (\d) = Events removed', kwargs['msg'])
        if result:
            self.reply('status: Iteration {itr}/10: Search Pass {ps}/10'.format(itr=self._reset_iterations+1, ps=(int(result.group(1))+1)))


    def _cache_resets(self, *args, **kwargs):
        # Ignoring reset 249 on chan 0 time 56584911 as found event within post time at offset 1171
        result = re.search('Ignoring reset \d+ on chan (\d+) time \d+ as found event within post time at offset (\d+)', kwargs['msg'])
        if result:
            self._reset_list.append(int(result.group(2)))

        result = re.search('Ignoring reset \d+ on chan (\d+) time \d+ as found reset within post time at offset (\d+)', kwargs['msg'])
        if result:
            self._reset_extra = True


    def _analyse_resets(self, *args, **kwargs):
        if not self._search_iterate:
            self._save_resets(args, kwargs)
            return

        self._process_reset_list()
        vals = self._cache['reset-hist'].values()

        # Search delay is too short
        if not len(vals):
            self.reply('status: *warn* No events found, something may be wrong...')
            self._save_resets()
            return

        self._reset_iterations += 1

        if self._reset_iterations > 10:
            self.reply('status: *warn* Have completed 10 iterations without finding a value. Something is wrong')
            return

        avg = round(sum(vals)/len(vals),1)
        std = round(math.sqrt(sum((x-avg)**2 for x in vals) / len(vals)),1)

        self._cache['reset-thresh'] = std*self._search_thresh
        if std <= 1:
            self._cache['reset-thresh'] += 1

        if max(vals) > std*self._search_thresh and std > 1:
        # elif max(vals) > avg*1.2 and max > 10:
            new_delay = self._last_search_delay+5
            self.reply('status: Significant spurious resets detected, max count {ct} (std {std}, avg {avg}) increasing search delay to: {nd}'.format(ct=max(vals), std=std, avg=avg, nd=new_delay))
            self.measure_reset_tail(delay=new_delay, sigma=self._last_sigma)

        # Histogram looks ok
        else:
            self._save_resets(args, kwargs)


    def _process_reset_list(self):
        hist = {}
        for e in self._reset_list:
            if not e in hist:
                hist[e] = 0

            hist[e] += 1

        self._cache['reset-hist'] = hist

    def _save_resets(self, *args, **kwargs):
        time.sleep(5)

        stretch = ''
        if 'msg' in kwargs:
            res = re.search('choosing stretch time (\d+)', kwargs['msg'])
            if res:
                stretch = res.group(1)


        fn = self._server.cwd()+'/tmp/resets.cmd'
        if os.path.isfile(fn):
            with open(fn) as fi:
                self.add_conf('reset-correct', fi.read())

        logger.info('Measure event tail finished, stretch {st}'.format(st=stretch))
        self.reply('status: Reset Correction Saved, search-delay: {delay}, stretch time: {stretch}'.format(delay=self._last_search_delay, stretch=stretch))


    @expose     
    def measure_event_xtk(self, *args, **kwargs):
        logger.info('Measuring event crosstalk')
        self._ensure('tmp')
        self._ensure('event_tail')

        first, last = self._get_first_last_ch()

        evtol = self._get_script_arg(kwargs, 0, '40')
        minev = self._get_script_arg(kwargs, 1, '500')
        maxev = self._get_script_arg(kwargs, 2, '700')
        
        np = 1 if self._playback_args else 10

        cmds  = XspressCommandList()
        cmds += 'xspress3 calib measure-resets2 0 average "event_xtk" hw-event first-src {first} last-src {last} min-event {minev} event-tolerance {evtol} max-event {maxev} num-pass {np} check-gr'.format(first=first, last=last, minev=float(minev), maxev=float(maxev), evtol=float(evtol), np=np)
        cmds += 'xspress3 calib calc-event-xtk 0 "event_xtk_phase1" "event_tail/xtk" first {first} last {last}'.format(first=first, last=last)

        self.register_callback_once('* 0', self._extk_start)
        self.execute(cmds.get())


    def _extk_start(self, *args, **kwargs):
        logger.info('Measure resets2 finished')
        self.register_callback_once('* 0', self._event_xtk_finished)

    def _event_xtk_finished(self, *args, **kwargs):
        logger.info('Measure event xtk finished')
        self.reply('status: Measure Event Xtk Finished')


    @expose
    def measure_gain(self, *args, **kwargs):
        logger.info('Measuring gain')
        self._ensure('tmp')
        self._gain_args = kwargs

        # if self._last_playback:
        # if self._playback_args:
        #     self.load_playback(disable=['gain'])
        # else:
        #     self.config(disable=['gain'])
        self.config_maybe_playback(disable=['gain'])

        self.csw(callback=self._gain_start)

    def _gain_start(self, *args, **kwargs):
        self.reply('status: Collecting data')
        self.register_callback_once('* 0', self._gain_finished)

    def _gain_finished(self, *args, **kwargs):
        kwargs = self._gain_args

        self.register_callback_once('Calculated Gain', self._save_gain)

        el = self._get_script_arg(kwargs, 0, 'Cu')
        bpkv = self._get_script_arg(kwargs, 1, 100)
        pk = self._get_script_arg(kwargs, 2, None)
        bstart = self._get_script_arg(kwargs, 3, None)
        bstop = self._get_script_arg(kwargs, 4, None)
        
        self.measure_res(element=el, pk=pk, bstart=bstart, bstop=bstop)

        self.add_conf('bpkv', bpkv)

        # Measure Gain
        # first = 0
        # last = self.conf('channels', 1) - 1
        first, last = self._get_first_last_ch()

        cmds  = XspressCommandList()
        cmds += 'xspress3 calib calc-gain 0 "{cwd}/tmp/set_gain.cmd" {bpkv} "measure_res" first {first} last {last}'.format(cwd=self._server.cwd(), first=first, last=last, bpkv=bpkv)
        cmds += 'printf "Calculated Gain" Direct'

        self.execute(cmds.get())


    def merge_conf(self, key, command, new):
        messages = new.split("\n")
        for m in messages:
            if m:
                cur = self.conf(key, '')
                lines = cur.split("\n")
                new = []
                found = None
                for i,l in enumerate(lines):
                    if l:
                        mat = re.match(command, m)
                        if mat:
                            if mat.group(0) in l:
                                logger.debug('Replacing {l} with {m}'.format(l=l, m=m))
                                lines[i] = m
                                found = True

                if found is None:
                    logger.debug('Adding {m}'.format(m=m))
                    new.append(m)

                if len(new):
                    new.append('')

                lines = filter(None, lines)

                self.add_conf(key,"\n".join(lines+new))


    def _save_gain(self, *args, **kwargs):
        logger.info('Saving gain')
        logger.debug('Called save gain')
        time.sleep(5)
        fn = self._server.cwd()+'/tmp/set_gain.cmd'
        if os.path.isfile(fn):
            with open(fn) as fi:
                cont = fi.read()
                # self.add_conf('scaling', cont)
                self.reply('status: Gain Saved')
                # self.reply(cont)
                self.execute(cont)
                self.merge_conf('scaling', 'xspress3 set-scaling \d -?\d', cont)

        # apply gain by reconfiging
        # if self._last_playback:
        # if self._playback_args:
        #     self.load_playback()
        # else:
        #     self.config()
        # self.config_maybe_playback()



    @expose
    def save_settings(self, *args, **kwargs):
        logger.info('Saving binary settings')
        self._ensure('settings')
        cmds =  XspressCommandList()
        cmds += 'xspress3 save-settings 0 "settings"'

        self.execute(cmds.get())

        link = self._get_script_arg(kwargs, 0, None)
        if link:
            logger.info('Creating EPICS links and .bashrc settings')
            path = '/etc/epics/xspress3/settings/{chan}channel'.format(chan=self.conf('channels', 1))
            if not os.path.exists(path):
                os.symlink(self._server.cwd()+'/settings', path)
            else:
                logger.warning('Not creating EPICS links, directory already exists: {p}'.format(p=path))

            nbrc = []
            bashrc = os.path.expanduser('~/.bashrc')
            with open(bashrc) as brc:
                for line in brc:
                    if not line.startswith('XSPRESS3_CHANNELS'):
                        nbrc.append(line)

            nbrc.append('#EPICS Xspress No Channels\nXSPRESS3_CHANNELS={chans}\n'.format(chans=self.conf('channels', 1)))

            with open (bashrc, 'w') as brw:
                for l in nbrc:
                    brw.write(l)




    @expose
    def measure_res(self, *args, **kwargs):
        logger.info('Measuring resolution')
        # Point 0 : Fitted posn=804.085, Hgt=491419, FWHM (kev)=0.223763, sigma=9.50178, lor_wid=11.1881, lor_frac=0.416015
        
        el = self._get_script_arg(kwargs, 0, 'Cu')
        pk = self._get_script_arg(kwargs, 1, None)

        if 'element' in kwargs:
            el = kwargs['element']
        if 'pk' in kwargs:
            pk = kwargs['pk']

        bstart = 300
        bstop = 2000

        if pk:
            bstart = 10
            bstop = 2000

        if 'bstart' in kwargs:
            if kwargs['bstart']:
                bstart = kwargs['bstart']

        if 'bstop' in kwargs:
            if kwargs['bstop']:
                bstop = kwargs['bstop']

        last = self.conf('channels', 1) - 1
        cmds  = XspressCommandList()
        # cmds += 'set-func "ny" "unif-get-ny %xsp_path"'
        # cmds += 'first=0'
        # cmds += 'last=%ny-1'
        # cmds += 'peak-fit unified %xsp_path 300 {first} 0 2000 {last} 0 "resol{lf}" x {el}'.format(first=0, last=last, el=el.lower(), lf=last)
        if pk:
            cmds += 'peak-fit unified %xsp_path {bstart} {first} 0 {bstop} (%ny-1) 0 "measure_res" x peak0 {pk:.4f}'.format(first=0, last=last, pk=float(pk), lf=last, bstart=bstart, bstop=bstop)
        else:
            cmds += 'peak-fit unified %xsp_path {bstart} {first} 0 {bstop} (%ny-1) 0 "measure_res" x {el}'.format(first=0, last=last, el=el.lower(), lf=last, bstart=bstart, bstop=bstop)
        # cmds += 'peak-fit unified %xsp_path 300 0 0 2000 0 0 "resol1" x {0}'.format(el.lower())
        self.execute(cmds.get())

        self.reply('status: Measuring Resolution')

    def _reply_fwhm(self, *args, **kwargs):
        if 'msg' in kwargs:
            res = re.search('Point (\d+) : Fitted posn=(\d+(\.\d+)?), Hgt=\d+(\.\d+)?, FWHM \(kev\)=(\d+\.\d+)', kwargs['msg'])
            if res:
                self.reply('status: Channel: {chan} Centre: {centre} FWHM: {fwhm}'.format(chan=res.group(1), centre=res.group(2), fwhm=res.group(5)))



    @expose
    def dtc_from_trigger(self, *args, **kwargs):
        self._ensure('tmp')
        self.register_callback_once('* 0', self._save_dtc)
        self.execute('xspress3 dtc from-trigger 0 "tmp/dtc_trigger.cmd"')

    def _save_dtc(self, *args, **kwargs):
        logger.debug('Called save dtc')
        fn = self._server.cwd()+'/tmp/dtc_trigger.cmd'
        if os.path.isfile(fn):
            with open(fn) as fi:
                cont = fi.read()

                self.add_conf('dtc', cont)

                cmds = XspressCommandList()
                cmds += self.conf('dtc', '')
                self.execute(cmds.get())


    def get_temps(self):
        cmds  = XspressCommandList()
        cmds += 'xspress3 dma read-fpga-temp 0 0'
        cmds += 'xspress3 dma read-adc-temp 0 0'
        self.execute(cmds.get())

    def _parse_temps2(self, *args, **kwargs):
        if 'msg' in kwargs:
            # print 'temps', kwargs['msg']
            
            # Card=0    65.089  65.089  0.993   1.790   0.999   0.996   1.789   1.486        
            # 
            # or sometimes:
            # # Card=0
            #     66.811  68.042  0.993   1.790   0.996   0.996   1.790   1.487
            result = re.search('\t(\d+\.\d+)\t(\d+\.\d+)\s+\d+\.\d+\s+\d+\.\d+\s+\d+\.\d+\s+\d+\.\d+\s+\d+\.\d+\s+\d+\.\d+', kwargs['msg'])
            if result:
                # print 'fpga', result
                self._cache['temps']['fpga'][0].append([time.time(), float(result.group(1))])
                self._cache['temps']['fpga'][1].append([time.time(), float(result.group(2))])

    def _parse_temps(self, *args, **kwargs):
        if 'msg' in kwargs:
            # Card=0    33  49  48.5    60
            result = re.search('Card=0\s+(\d+(.\d+)?)\s+(\d+(.\d+)?)\s+(\d+(.\d+)?)\s+(\d+(.\d+)?)\s+$', kwargs['msg'])
            if result:
                # print 'adc', result, result.group(0)
                self._cache['temps']['adc'][0].append([time.time(), float(result.group(5))])
                self._cache['temps']['adc'][1].append([time.time(), float(result.group(7))])



    _gains = [
        [7, 7, 1.43, 3.1],
        [6, 7, 1.36, 3.0],
        [3, 7, 1.24, 3.0],
        [2, 7, 1.16, 2.9],
        [7, 5, 1.14, 2.9],
        [6, 5, 1.08, 2.8],
        [5, 7, 1.04, 2.8],
        [3, 5, 0.99, 2.9],
        [4, 7, 0.96, 2.8],
        [2, 5, 0.93, 2.8],
        [7, 3, 0.86, 2.8],
        [1, 7, 0.85, 2.8],
        [5, 5, 0.83, 2.7],
        [6, 3, 0.82, 2.8],
        [4, 5, 0.77, 2.6],
        [0, 7, 0.77, 2.7],
        [3, 3, 0.74, 2.7],
        [2, 3, 0.70, 2.7],
        [1, 5, 0.67, 2.6],
        [5, 3, 0.62, 2.7],
        [0, 5, 0.61, 2.6],
        [4, 3, 0.58, 2.7],
        [7, 1, 0.57, 2.8],
        [6, 1, 0.54, 2.8],
        [1, 3, 0.51, 2.7],
        [3, 1, 0.49, 2.8],
        [2, 1, 0.46, 2.8],
        [0, 3, 0.46, 2.6],
        [5, 1, 0.41, 2.8],
        [4, 1, 0.38, 2.8],
        [1, 1, 0.34, 2.8],
        [0, 1, 0.31, 2.8],
    ]


    def get_gains(self):
        maxv = 0.31*8
        gains = []
        for i,g in enumerate(self._gains):
            gains.append([i,g[0], g[1], g[2], round(maxv/g[2],2), g[3]])

        return gains


    @expose
    def set_gain_offset(self, *args, **kwargs):
        first, last = self._get_first_last_ch()
        self._gain_chan = first
        self._gain_data = {}

        self._setup_gain_scope()

    def _setup_gain_scope(self):
        self._iterations = 0
        self._last_gain = 0
        self._gain_reduction = 0
        self._last_offset = 32768
        self._at_max_gain = False

        logger.debug('Setup chan {c}'.format(c=self._gain_chan))
        self.register_callback_once('* 0', self._scope_offset_initial)
        self.execute('xspress3 scope set-options 0 -1 set-streams 1')

    def _scope_offset_initial(self, *args, **kwargs):
        self.register_callback_once('* 0', self._scope_gain_initial)
        self.execute('xspress3 adc-board set-offset 0 {chan} 1 32768'.format(chan=self._gain_chan))

    def _scope_gain_initial(self, *args, **kwargs):
        self.register_callback_once('* 0', self._scope_stream_initial)
        self.execute('xspress3 adc-board set-gain 0 {chan} 1 0 1'.format(chan=self._gain_chan))

    def _scope_stream_initial(self, *args, **kwargs):
        cpc = self.conf('channels', 1)/self.conf('cards', 1)
        card = int(math.floor(self._gain_chan / cpc))
        channel = int(self._gain_chan % cpc)

        self.register_callback_once('* 0', self._scope_go_start)
        if self._generation.get('generation') == 3:
            self.execute('xspress3 scope v7-setup0-5 0 {card} 0 {chan} inp'.format(card=-1, chan=channel))
        else:
            self.execute('xspress3 scope x3m-setup0-4 0 {card} 0 {chan} inp'.format(card=-1, chan=channel))

    def _scope_go_start(self, *args, **kwargs):
        logger.info('Starting gain / offset on ch{c}'.format(c=self._gain_chan))
        self._get_limits()


    def _get_limits(self, *args, **kwargs):
        if self._generation.get('generation') == 3:
            self.register_callback_once('* 400', self._scope_finished_go)
        else:
            self.register_callback_once('* 0', self._scope_finished_go)
        self.execute('xspress3 start 0 read')


    def _scope_finished_go(self, *args, **kwargs):
        cpc = self.conf('channels', 1)/self.conf('cards', 1)
        card = int(math.floor(self._gain_chan / cpc))

        mod = ScopeModule(module='xsp3_scope0')
        lims = mod.get_limits(card,0)

        max_codes = 65535
        min_codes = 6000
        mid_codes = int((max_codes +1) / 2)
        multiplier = 0.4 + ( (1-((self._gains[self._last_gain][2]  - 0.31) / (1.43 - 0.31))) * 0.6 )
        logger.info('Gain: {g} Multiplier: {m}'.format(g=self._gains[self._last_gain][2], m=multiplier))
        max_cent_error = 0.03

        logger.info('Gain scope finished')

        rng = lims['max'] - lims['min']
        cen = int((lims['max'] - lims['min'])/2 + lims['min'])

        self.reply('status: Channel: {chan} Range: {rng} Center: {cen}'.format(chan=self._gain_chan, rng=rng, cen=cen))

        if rng < 50  and abs(cen-mid_codes) < 200:
            self.reply('status: Range/Offset Error: No Detector Connected')
            return

        if self._last_gain == 0 and lims['max_count'] > 100 and lims['min_count'] > 100:
            self.reply('status: Range/Offset Error: Detector out of Range')
            return


        if self._iterations < 10:
            # Wide open, need to adjust offset
            if (cen - mid_codes) > (max_cent_error*max_codes) and self._last_offset < max_codes:
                self._last_offset += int((cen - mid_codes)*multiplier)
                if self._last_offset > max_codes:
                    self._last_offset = max_codes
                self.register_callback_once('* 0', self._get_limits)
                self.execute('xspress3 adc-board set-offset 0 {chan} 1 {offset}'.format(chan=self._gain_chan, offset=self._last_offset))
                self._iterations += 1
                return

            if (mid_codes - cen) > (max_cent_error*max_codes) and self._last_offset > min_codes:
                self._last_offset += int((cen - mid_codes)*multiplier)
                if self._last_offset < min_codes:
                    self._last_offset = min_codes
                self.register_callback_once('* 0', self._get_limits)
                self.execute('xspress3 adc-board set-offset 0 {chan} 1 {offset}'.format(chan=self._gain_chan, offset=self._last_offset))
                self._iterations += 1
                return


            ce = abs(cen-mid_codes)/max_codes
            logger.info('Centring error: {err}'.format(err=ce))

            if (lims['max_count'] > 100 and self._last_offset == max_codes) or (lims['min_count'] > 100 and self._last_offset == min_codes):
                if self._last_gain > min_codes:
                    self._last_gain -= 1
                    self.register_callback_once('* 0', self._get_limits)
                    self.execute('xspress3 adc-board set-gain 0 {chan} 1 {g1} {g2}'.format(chan=self._gain_chan, g1=self._gains[self._last_gain][0], g2=self._gains[self._last_gain][1]))
                    self._gain_reduction = 10
                    return

            else:
                full_range = 0.85 - ce*2 - self._gain_reduction
                logger.info('Expected full range {r} Codes: {c} Reduction: {gr}'.format(r=full_range, c=full_range*max_codes, gr=self._gain_reduction))
                if (rng / max_codes) < full_range and not self._at_max_gain:
                    inc = full_range / (rng/max_codes)
                    aim = self._gains[self._last_gain][2]*inc
                    logger.info('Current gain: {g} Inc: {i} Aim {a}'.format(g=self._gains[self._last_gain][2], i=inc, a=aim))

                    found = False
                    for i,g in enumerate(self._gains):
                        # if g[2] > aim:
                        if g[2] > (aim*1.01):
                            found = True
                            logger.info('New gain: {g}'.format(g=g[2]))
                            self.register_callback_once('* 0', self._get_limits)
                            self.execute('xspress3 adc-board set-gain 0 {chan} 1 {g1} {g2}'.format(chan=self._gain_chan, g1=g[0], g2=g[1]))
                            self._last_gain = i

                            break

                    if not found:
                        g = self._gains[-1]
                        logger.warning('Gain not found, setting highest: {g}'.format(g=g[2]))
                        self.register_callback_once('* 0', self._get_limits)
                        self.execute('xspress3 adc-board set-gain 0 {chan} 1 {g1} {g2}'.format(chan=self._gain_chan, g1=g[0], g2=g[1]))
                        self._at_max_gain = True
                        self._last_gain = len(self._gains) - 1

                    self._iterations += 1
                    return

            self.reply('status: Gain/Offset Iteration {it}'.format(it=self._iterations))

        ce = abs(cen-mid_codes)/max_codes
        final_range = rng/max_codes*100
        logger.info('Final range {r}'.format(r=final_range))
        self.reply('status: Channel: {channel} Range/Offset Finished - Centring Error: {ce:.1f}%, Range: {rng:.1f}%'.format(ce=ce*100, rng=final_range, channel=self._gain_chan))

        if lims['max_count'] > 100 and lims['min_count'] > 100:
            self.reply('status: Range/Offset Error: Detector out of Range')
            return

        self._gain_data[self._gain_chan] = { 
            'centre': cen,
            'range': rng,
            'offset': self._last_offset,
            'gain': self._gains[self._last_gain][2],
            'gcmd': 'xspress3 adc-board set-gain 0 {chan} 1 {g1} {g2}'.format(chan=self._gain_chan, g1=self._gains[self._last_gain][0], g2=self._gains[self._last_gain][1]),
            'ocmd': 'xspress3 adc-board set-offset 0 {chan} 1 {off}'.format(chan=self._gain_chan, off=self._last_offset)
        }

        first, last = self._get_first_last_ch()
        if self._gain_chan < last:
            self._gain_chan += 1
            self._setup_gain_scope()
            return


        gain_cmd = []
        offset_cmd = []
        for c,d in self._gain_data.iteritems():
            gain_cmd.append(d['gcmd'])
            offset_cmd.append(d['ocmd'])

        self.add_conf('adc-gain', "\n".join(gain_cmd))
        self.add_conf('adc-offset', "\n".join(offset_cmd))


        self.reply('status: Range/Offset Complete')

        self._ensure('go')
        log = '{root}/go/{file}.json'.format(root=self._server.cwd(), file=time.strftime('%Y%m%d_%H%M%S'))
        with open(log, 'w') as log:
            log.write(json.dumps(self._gain_data))


    def _translate_offset(self, codes):
        code_range = (1<<16) - 6000
        if codes < 6000:
            codes = 6000

        volt_range = 4 - -3.3

        return ( ((codes - 6000) / code_range) * volt_range ) - 3.3

    def go_logs(self):
        files = glob.glob('{root}/go/*.json'.format(root=self._server.cwd()))

        rows = []
        for file in files:
            with open(file) as content:
                js = json.load(content)
                row = {
                    'date': datetime.fromtimestamp(os.path.getmtime(file)).strftime('%d-%m-%Y %H:%M:%S') 
                }

                chs = []
                for ch,vals in js.iteritems():
                    vals['channel'] = int(ch)
                    vals['rpc'] = vals['range']/65536*100
                    vals['ce'] = abs(vals['centre']-(65536/2))/65536*100

                    vals['vpk'] = 1.04/vals['gain']*2.64*(vals['rpc']/100)
                    vals['vof'] = self._translate_offset(vals['offset'])
                    vals['vlow'] = (-vals['vpk'] / 2) + vals['vof']
                    vals['vhigh'] = (vals['vpk'] / 2) + vals['vof']
                    chs.append(vals)

                row['channels'] = chs
                rows.append(row)

        return rows


    @expose
    def calc_noise(self, *args, **kwargs):
        logger.info('Measuring noise')
        self._clean_hist_noise()
        self._noise_chan = int(self._get_script_arg(kwargs, 0, 0))
        self._noise_open = int(self._get_script_arg(kwargs, 1, 0))

        self._last_gain = 0
        self._setup_calc_noise()


    def _setup_calc_noise(self, *args, **kwargs):
        if self._generation.get('generation') == 2 or self._generation.get('generation') == 3:
            if 'callback' in kwargs:
                self.register_callback_once('* 0', kwargs['callback'])
            else:
                self.register_callback_once('* 0', self._do_calc_noise)

            self.execute('xspress3 adc-board set-gain 0 {chan} 1 {g1} {g2}'.format(chan=self._noise_chan, g1=self._gains[self._last_gain][0], g2=self._gains[self._last_gain][1]))
        else:
            if 'callback' in kwargs:
                kwargs['callback']()
            else:
                self._do_calc_noise()


    def _do_calc_noise(self, *args, **kwargs):
        if 'callback' in kwargs:
            self.register_callback_once('* 0', kwargs['callback'])
        elif self._last_gain == 0:
            self.register_callback_once('* 0', self._do_setup_noise_scope)
        else:
            self.register_callback_once('* 0', self._do_process_noise)

        self.execute('xspress3 calib hist-scope 0 full-width chan {chan}'.format(chan=self._noise_chan))


    def _do_setup_noise_scope(self, *args, **kwargs):
        cpc = self.conf('channels', 1)/self.conf('cards', 1)
        card = int(math.floor(self._noise_chan / cpc))
        channel = int(self._noise_chan % cpc)

        if 'callback' in kwargs:
            self.register_callback_once('* 0', kwargs['callback'])
        else:
            self.register_callback_once('* 0', self._run_noise_scope)

        if self._generation.get('generation') == 3:
            self.execute('xspress3 scope v7-setup0-5 0 {card} 0 {chan} inp'.format(card=card, chan=channel))

        elif self._generation.get('generation') == 2:
            self.execute('xspress3 scope x3m-setup0-4 0 {card} 0 {chan} inp'.format(card=card, chan=channel))
        else:
            self.execute('xspress3 scope setup0 0 {card} {chan} inp'.format(card=card, chan=channel))


    def _run_noise_scope(self, *args, **kwargs):
        self.scope(callback=self._do_process_noise)


    def _do_process_noise(self, *args, **kwargs):
        noise = DataModule(module='xspress3_noise').get_data(end_y=8)

        data = {
            'time': time.time(),
            'open': self._noise_open,
            'chan': self._noise_chan,
            'gain': self._last_gain,
            'generation': self._generation.get('generation'),
            'offset': noise['data'][0][self._noise_chan],
            'stddev': noise['data'][1][self._noise_chan],
            'min': noise['data'][2][self._noise_chan],
            'max': noise['data'][3][self._noise_chan],
        }

        if self._last_gain == 0:
            fft = ScopeModule(module='xsp3_scope0').get_fft(0, 0)
            data['fft'] = { 'xf': fft['xf'], 'yf': fft['yf'] }

            hist = DataModule(module='xspress3_hist').get_data(end_y=self._noise_chan+1)
            data['hist'] = hist['data'][self._noise_chan]


        ser = self.conf('serial', 'x3_001')
        self._ensure('commission')
        self._ensure('commission/{serial}'.format(serial=ser))
        file = '{root}/commission/{serial}/noise.json'.format(root=self._server.cwd(), serial=ser)

        current = []
        if os.path.exists(file):
            with open(file) as js:
                current = json.loads(js.read())

                remid = -1
                for i,c in enumerate(current):
                    if c['chan'] == self._noise_chan and c['gain'] == self._last_gain and c['open'] == self._noise_open:
                        remid = i
                if remid > -1:
                    del current[remid]

        current.append(data)

        with open(file, 'w') as js:
            js.write(json.dumps(current, sort_keys=True, indent=4))


        if self._generation.get('generation') == 2 or self._generation.get('generation') == 3:
            if self._last_gain < len(self._gains) - 1:
                self._last_gain += 1
                self._setup_calc_noise()
                return

        logger.info('Measure noise finished')
        self.reply('Measure Noise Finished')



    def _clean_hist_noise(self):
        if os.path.exists('/dev/shm/xspress3_noise'):
            os.unlink('/dev/shm/xspress3_noise')
        
        if os.path.exists('/dev/shm/xspress3_hist'):
            os.unlink('/dev/shm/xspress3_hist')


    @expose
    def measure_sig(self, *args, **kwargs):
        logger.info('Measuring signal')
        self._clean_hist_noise()

        self._noise_chan = int(self._get_script_arg(kwargs, 0, 0))
        self._sig_voltage = [self._get_script_arg(kwargs, 1, ''), self._get_script_arg(kwargs, 2, '')]

        self._setup_calc_noise(callback=self._setup_measure_sig)


    def _setup_measure_sig(self, *args, **kwargs):
        self._do_calc_noise(callback=self._prepare_measure_sig)
        

    def _prepare_measure_sig(self, *args, **kwargs):
        self._do_setup_noise_scope(callback=self._run_sig_scope)


    def _run_sig_scope(self, *args, **kwargs):
        self.scope(callback=self._do_measure_sig)


    def _do_measure_sig(self, *args, **kwargs):
        scope = ScopeModule(module='xsp3_scope0')

        cpc = self.conf('channels', 1)/self.conf('cards', 1)
        card = int(math.floor(self._noise_chan / cpc))
        channel = int(self._noise_chan % cpc)

        page = scope.get_stream(card, 0, start=0, length=8192)
        lims = scope.get_limits(card, 0)
        fft = scope.get_fft(card, 0)
        hist = DataModule(module='xspress3_hist').get_data(end_y=self._noise_chan+1)

        data = {
            'time': time.time(),
            'chan': self._noise_chan,
            'vpp': self._sig_voltage[0],
            'voff': self._sig_voltage[1],
            'min': lims['min'],
            'max': lims['max'],
            'freq': fft['maxf'],
            'data': page['data'],
            'hist': hist['data'][self._noise_chan],
        }

        ser = self.conf('serial', 'x3_001')
        self._ensure('commission')
        self._ensure('commission/{serial}'.format(serial=ser))
        file = '{root}/commission/{serial}/signal.json'.format(root=self._server.cwd(), serial=ser)

        current = []
        if os.path.exists(file):
            with open(file) as js:
                current = json.loads(js.read())

                remid = -1
                for i,c in enumerate(current):
                    if c['chan'] == self._noise_chan and c['freq'] == fft['maxf']:
                        remid = i
                if remid > -1:
                    del current[remid]


        current.append(data)

        with open(file, 'w') as js:
            js.write(json.dumps(current, sort_keys=True, indent=4))

        logger.info('Measure signal finished')
        self.reply('Measure Signal Finished')


    @expose
    def test_playback(self, *args, **kwargs):
        logger.info('Testing playback mode')
        self.csw(time=1,callback=self._start_playback_mca)

    def _start_playback_mca(self, *args, **kwargs):
        self.register_callback_once('* 0', self._save_playback_mca)

    def _save_playback_mca(self, *args, **kwargs):
        mcas = self._generation.hist()
        data = []

        for m in mcas:
            data.append({
                'time': time.time(),
                'chan': m['channel'],
                'data': m['data'],
                'counts': m['counts'],
                'dt': m['dt'],
                'ticks': m['scalars']['time'],
                'allevent': m['scalars']['allevent'],
            })

        ser = self.conf('serial', 'x3_001')
        self._ensure('commission')
        self._ensure('commission/{serial}'.format(serial=ser))
        file = '{root}/commission/{serial}/playback.json'.format(root=self._server.cwd(), serial=ser)

        with open(file, 'w') as js:
            js.write(json.dumps(data, sort_keys=True, indent=4))

        logger.info('Testing playback mode finished')
        self.reply('Test Playback Finished')


    def get_tests(self):
        dirs = []
        if os.path.exists(os.path.join(self._server.cwd(),'commission')):
            for f in os.listdir(os.path.join(self._server.cwd(),'commission')):
                d = os.path.join(self._server.cwd(),'commission',f)
                if os.path.isdir(d):
                    files = [ tf.replace(d+'/','') for tf in glob.glob(d+'/*.json')]
                    date = datetime.fromtimestamp(os.path.getmtime(d)).strftime('%d-%m-%Y %H:%M:%S')
                    dirs.append({ 
                        'date': date,
                        'name': f, 
                        'files': files,
                        'title': '{name} ({date})'.format(name=f, date=date)
                    })

        return dirs


    def download_test(self, test):
        if re.match('\w+', test):
            tp = os.path.join(self._server.cwd(),'commission',test)
            if os.path.exists(tp):
                out = '{cwd}/commission/{test}.tar.gz'.format(cwd=self._server.cwd(), test=test)

                with tarfile.open(out, "w:gz") as tar:
                    tar.add(tp, arcname=test)

        return { 'file': out }


    def get_test_file(self, test, file):
        files = ['noise', 'signal', 'playback', 'temperatures']
        if re.match('\w+', test):
            if files.index(file) > -1:
                fp = os.path.join(self._server.cwd(),'commission',test,file+'.json')
                if os.path.exists(fp):
                    with open(fp) as f:
                        return json.loads(f.read())


    @expose
    def timing_loop(self, *args, **kwargs):
        self.execute('xspress3 set-timing 0 -1 loop-io')


    @expose
    def get_temp(self, *args, **kwargs):
        self.register_callback_once('\t', self._parse_temp)
        self.execute('xspress3 dma read-adc-temp 0 -1')


    @expose
    def set_temp(self, *args, **kwargs):
        temp = self._get_script_arg(kwargs, 0, 20)
        self.execute('xspress3 dma set-adc-temp 0 -1 {temp}'.format(temp=temp))


    def _parse_temp(self, *args, **kwargs):
        logger.debug('_parse_temp: {kw}'.format(kw=kwargs))
        if 'msg' in kwargs:
            #   33  49  48.5    60
            result = re.search('\t(\d+(.\d+)?)\s+(\d+(.\d+)?)\s+(\d+(.\d+)?)\s+(\d+(.\d+)?)', kwargs['msg'])
            if result:
                data = {
                    'time': time.time(),
                    't1': result.group(1),
                    't2': result.group(3),
                    't3': result.group(5),
                    't4': result.group(7),
                }

                ser = self.conf('serial', 'x3_001')
                self._ensure('commission')
                self._ensure('commission/{serial}'.format(serial=ser))
                file = '{root}/commission/{serial}/temperatures.json'.format(root=self._server.cwd(), serial=ser)

                with open(file, 'w') as js:
                    js.write(json.dumps([data], sort_keys=True, indent=4))

                self.reply('Measured Temperatures')
