define(['marionette',
    'views/testreport',
    'collections/tests',
    'models/test',
    'views/playback',
    'utils',
    'tpl!templates/testing.html'
], function(Marionette, TestReportView, Tests, NoiseModel, PlaybackView, utils, template) {
       

    return Marionette.LayoutView.extend({
        template: template,

        regions: {
            rwrap: '.wrap',
            rconfig: '.config',
            rpb: '.pbwrap',
        },

        ui: {
            steps: '.steps',

            test: 'select[name=test]',
            chs: 'select[name=channels]',
            ch: 'select[name=channel]',
            temp: 'input[name=temp]',
            vpp: 'input[name=vpp]',
            voff: 'input[name=voff]',

            open: 'input[name=open]',
            serial: 'input[name=serial]',
        },

        events: {
            'change @ui.chs': 'updateChannel',
            'change @ui.test': 'showReport',
            'click a.pb': 'runPlaybackTest',
            'click a.loop': 'enableTTLLoop',
            'click a.gt': 'getTemps',
            'click a.st': 'setTemp',
            'click a.sig': 'runSignalTest',
            'click a.noi': 'runNoiseTest',
            'change @ui.serial': 'updateSerial',
            'click a.dlt': 'downloadTest',
            'click a.close': 'closeReport',
        },

        downloadTest: function(e) {
            e.preventDefault()
            window.location.href = '/api/tests/download/'+this.ui.test.val()
        },

        updateSerial: function() {
            var ser = this.calibconfig.settings.findWhere({ name: 'serial' })
            if (ser) {
                ser.set({ value: this.ui.serial.val() })
                ser.save()
            }
        },

        updateChannel: function(e) {
            this.calibconfig.ui.ch.val(this.ui.chs.val()).trigger('change')
        },


        runPlaybackTest: function(e) {
            e.preventDefault()

            this.disable(e.target)
            this.server.runScript({ script: 'test_playback' })
        },


        enableTTLLoop: function(e) {
            e.preventDefault()
            this.server.runScript({ script: 'timing_loop' })
        },


        getTemps: function(e) {
            e.preventDefault()
            this.disable(e.target)
            this.server.runScript({ script: 'get_temp' })
        },


        setTemp: function(e) {
            e.preventDefault()
            this.server.runScript({ script: 'set_temp', args: [this.ui.temp.val()] })
        },


        runSignalTest: function(e) {
            e.preventDefault()

            utils.confirm({
                title: 'Run Signal Test',
                content: 'Please connect a signal generator with a sine wave to Channel: '+this.ui.ch.val(),
                callback: this.doRunSignalTest.bind(this, e)
            })
        },

        doRunSignalTest: function(e) {
            this.disable(e.target)
            this.server.runScript({ script: 'measure_sig', args: [this.ui.ch.val(), this.ui.vpp.val(), this.ui.voff.val()] })
        },


        runNoiseTest: function(e) {
            e.preventDefault()

            if (this.ui.open.is(':checked')) {
                var msg = ' make sure Channel: '+this.ui.ch.val()+' is unconnected'
            } else {
                var msg = app.generation.get('generation') == 2 || app.generation.get('generation') == 3
                    ? 'terminate with 50r'
                    : 'connect a dc source to'
            }

            utils.confirm({
                title: 'Run Noise Test',
                content: 'Please '+msg+' Channel: '+this.ui.ch.val(),
                callback: this.doRunNoiseTest.bind(this, e)
            })  
        },

        doRunNoiseTest: function(e) {
            this.disable(e.target)
            this.server.runScript({ script: 'calc_noise', args: [this.ui.ch.val(), this.ui.open.is(':checked') ? 1 : 0] })
        },

        
        disable: function(target) {
            this.ui.steps.find('li').addClass('disable')
            $(target).closest('li').removeClass('disable').addClass('active')
            $(target).closest('li').find('i').eq(0).addClass('fa-spin')
            this.trigger('disable')
        },

        reactivate: function() {
            console.log('reactivate')
            this.ui.steps.find('li').removeClass('disable').removeClass('active')
            this.ui.steps.find('i').removeClass('fa-spin')
            this.tests.fetch().done(this.populateTests.bind(this))
        },


        showReport: function(e) {
            var t = this.tests.findWhere({ name: this.ui.test.val() })
            if (t) this.rwrap.show(new TestReportView({ model: t }))
        },


        closeReport: function(e) {
            e.preventDefault()
            this.rwrap.empty()
        },


        updateChannels: function() {
            var chs = []
            _.each(_.range(parseInt(this.ui.chs.val())), function(c) {
                chs += '<option value="'+c+'">'+c+'</option>'
            })
            this.ui.ch.html(chs)
        },


        updateSettings: function(property, value) {
            console.log('setting', property, value)
            if (property == 'channels') {
                this.ui.chs.val(value)
                this.updateChannels()
            }
        },

        initialize: function(options) {
            this.server = options.server

            this.server.registerServerEvent({ regexp: /Measure Signal Finished/, event: 'signal:finished' })
            this.server.registerServerEvent({ regexp: /Measure Noise Finished/, event: 'noise:finished' })
            this.server.registerServerEvent({ regexp: /Test Playback Finished/, event: 'pb:finished' })
            this.server.registerServerEvent({ regexp: /Measured Temperatures/, event: 'temp:finished' })
            this.listenTo(this.server, 'signal:finished', this.reactivate, this)
            this.listenTo(this.server, 'noise:finished', this.reactivate, this)
            this.listenTo(this.server, 'pb:finished', this.reactivate, this)
            this.listenTo(this.server, 'temp:finished', this.reactivate, this)

            this.calibconfig = options.calibconfig.rconfig.currentView
            this.listenTo(this.calibconfig, 'setting:update', this.updateSettings, this)

            this.tests = new Tests()
            this.ready = this.tests.fetch()
        },

        onRender: function() {
            $.when(this.ready).done(this.populateTests.bind(this))
            this.ui.chs.html(this.calibconfig.generateChannels())

            var p = this.calibconfig.settingsPromise()
            p.done(this.populateSerial.bind(this))

            this.rpb.show(new PlaybackView({ server: this.server, settings: this.calibconfig.settings, 
                hideDL: true, hideChannelConfig: true, hideStreams: true, hideHeader: true }))
        },

        populateSerial: function() {
            var ser = this.calibconfig.settings.findWhere({ name: 'serial' })
            if (ser) this.ui.serial.val(ser.get('value'))
        },

        populateTests: function() {
            this.ui.test.html(this.tests.opts())
            this.ui.test.val(this.ui.serial.val())
            this.showReport()
        },


    })

})