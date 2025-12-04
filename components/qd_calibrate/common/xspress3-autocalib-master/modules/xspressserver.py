import socket
import select
import errno
import subprocess
import threading
import Queue
import time

import sys
import os
import stat
import signal
import re

import logging
logger = logging.getLogger('Server')


class NonBlockingStreamReader:

    def __init__(self, stream):
        self._s = stream
        self._q = Queue.Queue()

        def _populateQueue(stream, queue):
            # while True:
            #     line = stream.readline()
            #     if line:
            #         print 'line', line
            #         queue.put(line)
            #     stream.flush()

            for line in iter(stream.readline, b''):
                queue.put(line)

        self._t = threading.Thread(target = _populateQueue,
                args = (self._s, self._q))
        self._t.daemon = True
        self._t.start()

    def readline(self, timeout = None):
        # self._s.flush()

        try:
            lines = ''
            for _ in range(self._q.qsize()):
                lines += self._q.get(block = timeout is not None,
                    timeout = timeout)

            return lines
            # return self._q.get(block = timeout is not None,
            #         timeout = timeout)
        except Queue.Empty:
            return None


path = os.path.dirname(os.path.realpath(__file__))


class XspressServer(threading.Thread):

    _host = 'localhost'
    _port = 1972
    _baseip = None
    _buffer_size = 4096
    _process = None
    _basewd = '{path}/../calibration'.format(path=path)
    _path = '{path}/../bin/xspress3.server.6'.format(path=path)
    _socket = None
    
    _one_time_callbacks = {}
    _callbacks = {}
    _timed_callbacks = []

    _start_callback = None
    _last_status = False

    _initial_config = False

    _libx3_init = False


    def set_initial_config(self, status):
        self._initial_config = status

    def set_callback(self, callback):
        self._start_callback = callback

    def set_connected_callback(self, callback):
        self._connected_callback = callback

    def set_wdchange_callback(self, callback):
        self._wdchange_callback = callback


    def connected(self):
        return self._last_status

    def configured(self):
        return self._initial_config

    def libx3_init(self):
        return self._libx3_init

    def __init__(self, cmd_q=None, reply_q=None):
        logger.info('Starting xspress3.server and socket thread')
        super(XspressServer, self).__init__()

        if not os.path.exists(self._basewd):
            os.mkdir(self._basewd)

        self.create_wd('initial', change=True)

        self._alive = threading.Event()
        self._salive = threading.Event()
        self._alive.set()

        self._cmd_q = cmd_q or Queue.Queue()
        self._reply_q = reply_q or Queue.Queue()

        self.first = True

        self._last_ping = 0
        self._ping = None

    def set_get_cards(self, fn):
        self._get_ncards = fn

    def set_baseip(self, baseip):
        self._baseip = baseip


    def ping(self):
        ips = []
        for i in range(self._get_ncards()):
            o = self._baseip.split('.')
            o[3] = str(int(o[3])+1+i)
            ips.append(".".join(o))

        if self._ping is None:
            cmd = ['fping', '-u', '-r0']
            cmd.extend(ips)
            self._ping = subprocess.Popen(cmd, stdout=subprocess.PIPE)

        else:
            ret = self._ping.poll()
            if ret is not None:
                resp, err = self._ping.communicate()

                self._ping = None
                status = ret == 0
                
                if not status:
                    logger.info('Waiting for xspress on {ip} ({n} cards configured)'.format(ip=resp.strip().replace('\n', ','), n=self._get_ncards()))

                if status != self._last_status:
                    if not status:
                        self._reply_q.put('status: Cannot ping Xspress on {ip} (Waiting for {n} cards)\n'.format(ip=resp, n=self._get_ncards()))
                    else:
                        logger.info('Xspress pingable')

                    self._last_status = status

    def cwd(self):
        return self._cwd

    def register_callback_once(self, signal, callback):
        if not signal in self._one_time_callbacks:
            self._one_time_callbacks[signal] = []

        self._one_time_callbacks[signal].append(callback)

    def register_callback(self, signal, callback):
        if not signal in self._callbacks:
            self._callbacks[signal] = []

        # dont register the same fn more than once
        if callback in self._callbacks[signal]:
            return

        self._callbacks[signal].append(callback)

    def register_timed_callback(self, fn):
        self._timed_callbacks.append(fn)


    def connect(self):
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        self._connected = False

        tries = 0
        while not self._connected:
            try:
                self._socket.connect((self._host, self._port))
                self._connected = True
                logger.info('Connected to xspress3.server socket')
                if self._connected_callback:
                    self._connected_callback()
                    logger.info('Running config')
                    self.register_callback_once('xspress3 resize type=0', self._init_libx3)
                
            except:
                # if tries > 2:
                #     print 'Port in use, incrementing'
                #     self._port += 1
                #     self._kill_xs()
                #     self._start_xs()

                logger.warning('Waiting to reconnect to xspress3.server socket')
                time.sleep(5)
                # tries += 1


    def _init_libx3(self, *args, **kwargs):
        if self._start_callback:
            time.sleep(2)
            logger.info('Running libx3 init')
            self._start_callback()
            self._libx3_init = True


    def run(self):
        while not self._last_status and self._alive.isSet():
            if time.time() - self._last_ping > 10:
                self.ping()
                self._last_ping = time.time()

            time.sleep(5)

        if self._alive.isSet():
            self._start_xs()

        while self._alive.isSet():
            if self._salive.isSet():
                if time.time() - self._last_ping > 10:
                    self.ping()
                    self._last_ping = time.time()

                    # for cb in self._timed_callbacks:
                    #     cb()

                out = self._stdout.readline(0.1)
                if out:
                    # self._handle_callbacks(out)
                    out = out.replace('0:Print:', '')
                    self._reply_q.put(out)
                    for m in out.split('\n'):
                                logger.debug(m)

                err = self._stderr.readline(0.1)
                if err:
                    logger.error(out)
                    # self._handle_callbacks(out)
                    self._reply_q.put(err)

                # cmd queue
                try:
                    cmd = self._cmd_q.get(True, 0.1)
                    self.send(cmd)

                except Queue.Empty as e:
                    pass

                # print 'after cmd queue'

                # socket recieve
                if self._socket and self._connected:
                    ready = select.select([self._socket], [], [], 0.01)
                    if ready[0]:
                        try:
                            msg = self._socket.recv(self._buffer_size)
                        except socket.error as e:
                            if e.errno != errno.ECONNRESET:
                                raise
                            self.connect()

                        if msg:
                            self._handle_callbacks(msg)
                            self._reply_q.put(msg)
                            # for m in msg.split('\n'):
                            #     logger.debug(m)

                # print 'after socket read'
            else:
                time.sleep(5)


    def _handle_callbacks(self, msg):
        msgs = msg.split('\n')

        for m in msgs:
            to_run = []
            for e,fs in self._one_time_callbacks.iteritems():
                for f in fs:
                    if e in m:
                        to_run.append([e,f])

            for e,f in to_run:
                self._one_time_callbacks[e].remove(f)
                f(msg=m)


            for e,fs in self._callbacks.iteritems():
                if e in m:
                    for f in fs:
                        f(msg=m)


    def join(self, timeout=None):
        self._stop_xs()

        logger.info('Closing xspress3.server socket')
        if self._socket:
            self._socket.close()

        self._alive.clear()

        logger.info('Closing xspress3.server socket thread')
        threading.Thread.join(self, timeout)

    def send(self, message):
        # logger.debug('Sending: {msg}'.format(msg=message))
        if self._socket:
            self._socket.sendall(message)


    def _kill_xs(self):
        p = subprocess.Popen(['pgrep', '-l' , 'xspress3.server'], stdout=subprocess.PIPE)
        out, err = p.communicate()

        for line in out.splitlines():
            logger.warning('Found xspress3.server running, killing it ...')
            line = bytes.decode(line)
            pid = int(line.split(None, 1)[0])
            os.kill(pid, signal.SIGKILL)


    def _check_xs(self):
        if self._process is not None:
            if self._process.poll() is None and self._connected:
                return True
            else:
                return False
        else:
            return False


    def _start_xs(self):
        if self._process is not None:
            return

        self._kill_xs()

        logger.info('Starting xspress3.server process')
        if not (stat.S_IXUSR & os.stat(self._path)[stat.ST_MODE]):
            print 'X3 server not executable, making it so...'
            os.chmod(self._path, 0755)

        self._process = subprocess.Popen([self._path, "-port", "-vlog"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=self._cwd)
        # self._process = subprocess.Popen([self._path, "-port="+str(self._port), "-vlog"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=self._cwd)

        self._stdout = NonBlockingStreamReader(self._process.stdout)
        self._stderr = NonBlockingStreamReader(self._process.stderr)

        self._salive.set()

        self._initial_config = False
        self._libx3_init = False
        self.connect()


    def _stop_xs(self):
        logger.warning('Killing xspress3.server process')

        if self._socket is not None:
            # self._socket.shutdown()
            self._socket.close()
            self._socket = None

        if self._process is not None:
            self._process.kill()   
            self._process = None

        self._salive.clear()


    def create_wd(self, dir, change=False):
        new = '{base}/{dir}'.format(base=self._basewd, dir=dir)
        if not os.path.exists(new):
            os.mkdir(new)
            os.mkdir(new+'/playback')
        
        if change:
            self._cwd = new

    def change_wd(self, d):
        self._stop_xs()
        self.set_wd(d)
        self._start_xs()

    def set_wd(self, d):
        self._cwd = self._basewd + '/'+ d
        if self._wdchange_callback:
            self._wdchange_callback()

    def get_wds(self):
        dirs = []
        for f in os.listdir(self._basewd):
            if os.path.isdir(os.path.join(self._basewd,f)):
                d = { 'name': f, 'isSelected': False }
                if f == self._cwd.replace(self._basewd+'/', ''):
                    d['isSelected'] = True

                dirs.append(d)

        return dirs


