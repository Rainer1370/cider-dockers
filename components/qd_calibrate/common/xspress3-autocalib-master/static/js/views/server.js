define(['marionette',
    'models/reply',
    'models/cmd',
    'models/serverstatus',
    'tpl!templates/server.html',
	], function(Marionette, 
        Reply, Cmd, ServerStatus,
        template) {


    var Script = Backbone.Model.extend({
        idAttribute: 'stream',
        url: '/server/script',
    })


	return Marionette.LayoutView.extend({
        className: 'server',
		template: template,

        ui: {
            console: '.console',
            cmd: 'input[name=cmd]',
            st: 'a.start',
        },


        events: {
            'keyup @ui.cmd': 'sendCmdConsole',
            'click @ui.st': 'startStopServer',
        },

        _serverEvents: {},

        _history: [],
        _historyPosition: null,

        sendCmdConsole: function(e) {
            if (e.keyCode == '38') {
                if (this._history.length) {
                    if (this._historyPosition > 0) this._historyPosition--
                    this.ui.cmd.val(this._history[this._historyPosition])
                }
            }

            if (e.keyCode == '40') {
                if (this._history.length) {
                    if (this._historyPosition < this._history.length-1) this._historyPosition++
                    this.ui.cmd.val(this._history[this._historyPosition])
                }
            }

            if (e.keyCode == '13') {
                var val = this.ui.cmd.val()
                var self = this

                this._history.push(val)
                this._historyPosition = this._history.length

                if (val.startsWith('@')) {
                    var parts = val.replace('@', '').split(' ')
                    console.log('parts', parts, parts.slice(1))
                    this.runScript({
                        script: parts[0],
                        args: parts.slice(1),
                        callback: function() { self.ui.cmd.val('') }
                    })

                } else {
                    this.sendCmd({ 
                        message: val,
                        callback: function() { self.ui.cmd.val('') }
                    })
                }
            }
        },

        sendCmd: function(options) {
            if (!options.message) throw('No message supplied')
            this.cmd.set('message', options.message)
            this.cmd.save({}, {
                success: function() {
                    if (options.callback) options.callback()
                }
            })
        },

        runScript: function(options) {
            this.script.set('script', options.script)
            this.script.set('args', options.args)
            this.script.save({}, {
                success: function() {
                    if (options.callback) options.callback()
                }
            })
        },


        scope: function() {
            this.runScript({ script: 'scope' })
        },

        initialize: function(options) {
            this.sendCmd = _.debounce(this.sendCmd, 10)

            this.registerServerEvent({ regexp: /Received \d+ of \d+ bytes with \d+ errors in \d+ frames/, event: 'scope:update' })
            this.registerServerEvent({ regexp: /Scope Finished/, event: 'scope:update' })
            this.registerServerEvent({ regexp: /Reading \d+ bytes from each of \d+ scope DMA data buffers/, event: 'scope:update' })
            this.registerServerEvent({ regexp: /status: /, event: 'status:update' })

            this.listenTo(this, 'status:update', this.updateStatus, this)

            this._lastNetwork = null
            this._lastServer = null
            this._lastLibX3 = null

            this.serverstatus = new ServerStatus()
            this.listenTo(this.serverstatus, 'sync', this.updateServerStatus)
            this.serverstatus.fetch().done(this.setupMonitor.bind(this))
        },


        setupMonitor: function() {
            this.cmd = new Cmd()
            this.script = new Script()
            this.reply = new Reply()

            var gevent = this.serverstatus.get('gevent')

            if (gevent) {
                this.connectSocket()
                console.log('socket')

            } else {
                this.listenTo(this.reply, 'sync', this.updateConsole)
                this.reply.fetch()
            }
        },

        connectSocket: function() {
            this.socket = new WebSocket('ws://'+window.location.hostname+':'+window.location.port+'/api/server');
            this.socket.onmessage = this.parseSocket.bind(this)
            app.socket = this.socket

            var self = this
            this.socket.onopen = function(e) {
                console.log('ws openend', e)
                clearTimeout(self.pingTimeout)
                self.pingTimeout = setTimeout(self.ping.bind(self), 5000)
            }

            this.socket.onclose = function(e) {
                console.log('ws closed', e)
            }
        },

        ping: function() {
            if (this.socket.readyState != this.socket.CLOSED && this.socket.readyState != this.socket.CLOSING) {
                console.log('sending ping')
                this.socket.send('__ping__')
            } else {
                console.log('ws reconnecting')
                this.connectSocket()
            }
        },

        parseSocket: function(e) {
            // console.log('parse sock', e)
            if (e.data) {
                if (e.data == '__pong__') {
                    console.log('got pong')
                    clearTimeout(this.response)
                    this.pingTimeout = setTimeout(this.ping.bind(this), 5000)

                } else {
                    this.reply.set('response', e.data)
                    this.updateConsole()
                }
            }
        },


        startStopServer: function(e) {
            e.preventDefault()
            Backbone.ajax({
                url: app.apiurl+'/server/' + (this.serverstatus.get('status') ? 'stop' : 'start')
            })
        },

        updateServerStatus: function() {
            var s = this.serverstatus.get('status')
            if (s != this._lastServer) {
                if (s) {
                    this.ui.st.addClass('active')
                    this.ui.st.find('span').text('Stop')
                    this.ui.st.find('.fa').addClass('fa-spin')
                } else {
                    this.ui.st.removeClass('active')  
                    this.ui.st.find('span').text('Start')
                    this.ui.st.find('.fa').removeClass('fa-spin')
                } 

                this._lastServer = s
            }

            var n = this.serverstatus.get('network')
            if (n != this._lastNetwork || this._lastNetwork === null) {
                if (!n) {
                    app.popup({ title: 'No Network Connection', message: 'Waiting for network connection to Xspress. Expecting '+this.serverstatus.get('cards')+' card(s)' })
                    this.trigger('network', n)

                } else {
                    app.dismiss()
                    var self = this
                    app.generation.fetch().done(function() {
                        console.log('server fetched generation', n)
                        self.trigger('network', n)
                    })
                }

                this._lastNetwork = n
            }
        

            var lx = this.serverstatus.get('lx3')
            if (lx != this._lastLibX3) {
                this.fetchGenAndWait()
                this._lastLibX3 = lx
            }
        },

        fetchGenAndWait: function() {
            app.generation.fetch().done(this.checkGenStatus.bind(this))
        },

        checkGenStatus: function() {
            if (app.generation.get('label') != 'Error') {
                app.ready.resolve()
            }
        },

        network: function() {
            return this._lastNetwork
        },

        updateStatus: function(msg) {
            console.log('status', msg)
            app.status({ message: msg.replace('status: ', ''), timeout: 5000 })
        },

        registerServerEvent: function(options) {
            if (!(options.event in this._serverEvents)) this._serverEvents[options.event] = []

            var exists = false
            _.each(this._serverEvents[options.event], function(rx) {
                if (String(rx) == String(options.regexp)) exists = true
            })
            
            if (exists) return
            else this._serverEvents[options.event].push(options.regexp)
        },

        updateConsole: function(e) {
            resp = this.reply.get('response')
            if (resp) {
                var lines = resp.split('\n')
                _.each(lines, function(l, i) {
                    _.each(this._serverEvents, function(rl,e) {
                        _.each(rl, function(r,ri) {
                            if (r.test(l)) {
                                console.log('triggering', e, ri)
                                this.trigger(e, l)
                            }
                        }, this)
                    }, this)

                }, this)

                this.ui.console.append(resp)
                this.ui.console[0].scrollTop = this.ui.console[0].scrollHeight;
            }
        }



	})



})