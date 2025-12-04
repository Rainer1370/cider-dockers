define(['marionette',
  'views/playback',
  'collections/calibrationcommands',
  'collections/settings',
  'collections/wds',
  'models/wd',
  'collections/gains',

  'collections/modules',
  'models/module',
  'views/modal',
  'views/reset_hist',
  'views/calibeditor',
  'views/reset',
  'views/go_summary',

  'tpl!templates/calibrationconfig.html'
], function(Marionette, PlaybackView, CalibrationCommands, Settings, WDs, WD, Gains, Modules, Module, ModalView, ResetHist, CalibrationEditor, ResetEditor, GainOffsetSummary,
  template) {


    var GOItemView = Marionette.ItemView.extend({
        template: _.template('&nbsp; Channel: <%-channel%> <br />&nbsp; &nbsp; Gain: <select name="gain"></select> <br />&nbsp; &nbsp;  Offset: <input type="text" name="offset" /> codes <br />'),

        ui: {
            gain: 'select[name=gain]',
            offset: 'input[name=offset]'
        },

        events: {
            'change @ui.gain': 'updateGain',
            'change @ui.offset': 'updateOffset',
        },

        updateGain: function(e) {
            var g = this.getOption('gains').findWhere({ gainid: parseInt(this.ui.gain.val()) })
            if (g) this.model.set({ gain1: g.get('0'), gain2: g.get('1') })
        },

        updateOffset: function(e) {
            this.model.set({ offset: this.ui.offset.val() })
        },

        onRender: function() {
            this.ui.gain.html(this.getOption('gains').opts())
            var g = this.getOption('gains').findWhere({ '0': parseInt(this.model.get('gain1')), '1': parseInt(this.model.get('gain2')) })
            if (g) {
                this.ui.gain.val(g.get('gainid'))
            }
            this.ui.offset.val(this.model.get('offset'))
        }
    })


    var GOCollectionView = Marionette.CollectionView.extend({
        childView: GOItemView,
        childViewOptions: function() {
            return {
                gains: this.getOption('gains')
            }
        }
    })

       
    var GOView = Marionette.LayoutView.extend({
        template: _.template('<div class="rogs"></div>'),

        regions: {
            rogs: '.rogs'
        },

        initialize: function(options) {
            this.settings = options.settings
            this.calibrations = options.calibrations
            this.gains = options.gains

            this.ogs = new Backbone.Collection()
            this.listenTo(this.ogs, 'change', this.updateGO)

            this.listenTo(this.settings, 'sync', this.generateCollection)
            this.listenTo(this.calibrations, 'sync', this.generateCollection)

            this.generateCollection()
        },

        updateGO: function(m) {
            console.log('updatego', m, arguments)

            if ('gain1' in m.changed || 'gain2' in m.changed) {
                var gs = this.calibrations.findWhere({ type: 'adc-gain' })
                if (gs) {
                    gs.set('selected', m.get('channel'))
                    gs.set({ gain1: m.get('gain1'), gain2: m.get('gain2') })
                    gs.save()
                }
            }

            if ('offset' in m.changed) {
                var os = this.calibrations.findWhere({ type: 'adc-offset' })
                if (os) {
                    os.set('selected', m.get('channel'))
                    os.set({ value: m.get('offset') })
                    os.save()
                }
            }
        },


        generateCollection: function() {
            var channels = []
            var cc = this.settings.findWhere({ name: 'channels' })

            console.log(this.calibrations)

            var gs = this.calibrations.findWhere({ type: 'adc-gain' })
            var os = this.calibrations.findWhere({ type: 'adc-offset' })

            if (!gs || !os) return

            _.each(_.range(cc.get('value')), function(c) {
                if (c < gs.get('count')) {
                    gs.set('selected', c)
                    os.set('selected', c)

                    channels.push({ channel: gs.get('first-channel'), offset: os.get('value'), gain1: gs.get('gain1'), gain2: gs.get('gain2') })
                }
            }, this)

            this.ogs.reset(channels)
        },


        onRender: function() {
            this.rogs.show(new GOCollectionView({ 
                collection: this.ogs,
                gains: this.gains
            }))
        },
    })



    return Marionette.LayoutView.extend({
        template: template,

        regions: {
            pb: '.pb',
            gos: '.gos',
        },

        ui: {
            module: 'select[name=module]',

            inc:'.incounts',
            oc: '.outcounts',
            cr: '.countratio',

            ca: 'select[name=cards]',
            ch: 'select[name=channels]',
            fc: 'select[name=first_ch]',
            lc: 'select[name=last_ch]',
            el: 'select[name=element]',
            pk: 'input[name=peak]',

            sdelay: 'input[name=sdelay]',
            sthresh: 'input[name=sthresh]',
            siterate: 'input[name=siterate]',
            sscale: 'input[name=sscale]',

            cs: 'select[name=calibsettings]',
            ec: '.edit-calib',

            cwd: 'select[name=cwd]',

            ign: 'input[name=ignore]',

            bpkv: 'input[name=bpkv]',
            bstart: 'input[name=bstart]',
            bstop: 'input[name=bstop]',

            minev: 'input[name=minev]',
            maxev: 'input[name=maxev]',

            steps: '.steps',

            gain: 'select[name=gain]',
            offset: 'input[name=offset]',

            evwidth: 'input[name=evwidth]',
            evtol: 'input[name=evtol]',

            sra: 'input[name=runav]',

            wdname: 'input[name=wdname]',

            xtkmap: 'select[name=xtkmap]',
            xtkcor: 'input[name=xtkcor]',
            xtkminev: 'input[name=xtkminev]',
            xtkmaxev: 'input[name=xtkmaxev]',

            rstcor: 'input[name=rstcor]',
            epics: 'input[name=epics]',
        },

        events: {
            'click a.update': 'update',
            'click a.go': 'gainOffset',
            'click a.gor': 'gainOffsetReport',
            'click a.tt': 'triggerThreshold',
            'click a.ttp': 'triggerThresholdPlot',
            'click a.et': 'eventTiming',
            'click a.etp': 'eventTimingPlot',
            'click a.es': 'eventShape',
            'click a.esp': 'eventShapePlot',
            'click a.extk': 'eventCrossTalk',
            'click a.extkp': 'eventCrossTalkPlot',
            'click a.rt': 'resetTail',
            'click a.rtp': 'resetTailPlot',
            'click a.rhist': 'resetHistPlot',
            'click a.redit': 'editReset',
            'click a.eg': 'eventGain',
            'click a.egp': 'eventGainPlot',
            'click a.dtc': 'dtc',
            'click a.ss': 'saveSettings',
            'change @ui.module': 'loadModule',
            'click @ui.ec': 'editCalibration',

            'change @ui.ca': 'saveCards',
            'change @ui.ch': 'saveChannels',
            'change @ui.fc': 'saveFirstChannel',
            'change @ui.lc': 'saveLastChannel',
            'change @ui.el': 'saveElement',

            'change @ui.cwd': 'changeWD',
            'click a.createwd': 'addWD',

            'click @ui.sra': 'runAvg',

            'change @ui.xtkmap': 'setXtkMap',
            'click @ui.xtkcor': 'eventXtkCorr',
            'click @ui.rstcor': 'resetXtkCorr',
        },

        setXtkMap: function(e) {
            var xtkmap = this.calibrations.findWhere({ type: 'event-xtk-map' })
            if (xtkmap) {
                // console.log('selected', this.ui.xtkmap.val())
                xtkmap.set({'raw': _.result(xtkmap, '_command')+' 0 '+this.ui.xtkmap.val()+'\n' }, { silent: true })
                // console.log(xtkmap)
                xtkmap.save()
            }
        },


        runAvg: function(e) {
            var cc = this.calibrations.findWhere({ type: 'chan-cont' })

            if (!cc.get('shift-eng')) cc.set({ 'shift-eng': true, 'shift-eng-value': 2 })

            this.ui.sra.is(':checked') 
                ? cc.set({ 'run-ave-len': true, 'run-ave-len-value': 0 })
                : cc.set({ 'run-ave-len': false, 'run-ave-len-value': null })

            console.log('sav run av')
            cc.save()
        },

        bindRunAvg: function() {
            var cc = this.calibrations.findWhere({ type: 'chan-cont' })
            if (cc) {
                this.listenTo(cc, 'sync update', this.updateRunAvg)
                this.updateRunAvg()
            }
        },

        updateRunAvg: function(m) {
            console.log('update run ave')
            var cc = this.calibrations.findWhere({ type: 'chan-cont' })
            if (cc) {
                if (cc.get('run-ave-len') == true && cc.get('run-ave-len-value') != null) this.ui.sra.prop('checked', true)
                else this.ui.sra.prop('checked', false)
            }
        },


        eventXtkCorr: function(e) {
            var cc = this.calibrations.findWhere({ type: 'event-xtk' })
            if (this.ui.xtkcor.is(':checked')) {
                cc.set({'raw': _.result(cc, '_command')+' 0 -1 64 5 100 50 servo-delete delete-corrected\n' }, { silent: true })
            } else {
                cc.set({'raw': _.result(cc, '_command')+' 0 -1 \n' }, { silent: true })
            }

            console.log('sav event xtk corr')
            cc.save()
        },

        bindEventXtkCorr: function() {
            var cc = this.calibrations.findWhere({ type: 'event-xtk' })
            if (cc) {
                this.listenTo(cc, 'sync update', this.updateEventXtkCorr)
                this.updateEventXtkCorr()
            }
        },

        updateEventXtkCorr: function(m) {
            console.log('update event xtk corr')
            var cc = this.calibrations.findWhere({ type: 'event-xtk' })
            if (cc) {
                if (cc.get('servo-delete') == true && cc.get('delete-corrected') == true) this.ui.xtkcor.prop('checked', true)
                else this.ui.xtkcor.prop('checked', false)
            }
        },


        resetXtkCorr: function(e) {
            var gl = this.calibrations.findWhere({ type: 'glitch' })
            var gs = this.calibrations.findWhere({ type: 'glitch-stretch' })
            var sv = this.calibrations.findWhere({ type: 'servo' })

            if (this.ui.rstcor.is(':checked')) {
                gl.set({ 'global-level': true })
                gs.set({ 'from-trig': true })
                sv.set({ 'mask-glob-glitch': true })
            } else {
                gl.set({ 'global-level': false })
                gs.set({ 'from-trig': false })
                sv.set({ 'mask-glob-glitch': false })
            }

            console.log('sav reset xtk corr')
            gl.save()
            gs.save()
            sv.save()
        },

        bindResetXtkCorr: function() {
            var cc = this.calibrations.findWhere({ type: 'glitch' })
            if (cc) {
                this.listenTo(cc, 'sync update', this.updateResetXtkCorr)
                this.updateResetXtkCorr()
            }
        },

        updateResetXtkCorr: function(m) {
            console.log('update reset xtk corr')
            var gl = this.calibrations.findWhere({ type: 'glitch' })
            var gs = this.calibrations.findWhere({ type: 'glitch-stretch' })
            var sv = this.calibrations.findWhere({ type: 'servo' })

            if (cc) {
                if (gl.get('global-level') == true && gs.get('from-trig') == true) this.ui.rstcor.prop('checked', true)
                else this.ui.rstcor.prop('checked', false)
            }
        },


        templateHelpers: function() {
            return {
                APIURL: app.apiurl,
                GENERATION: app.generation.get('generation'),
            }
        },


        savePlayback: function(e) {
            this.pbview.savePlayback(e)
        },

        pbSaved: function(e) {
            // console.log('playback saved from calibconfig')
            this.trigger('playback:saved')
        },

        saveCards: function(e) {
            if (!this.settings) return
            var cm = this.settings.findWhere({ name: 'cards' })
            if (cm) {
                cm.set('value', this.ui.ca.val())
                cm.save()
            }
        },

        saveChannels: function(e) {
            if (!this.settings) return
            var cm = this.settings.findWhere({ name: 'channels' })
            if (cm) {
                this.trigger('setting:update', 'channels', this.ui.ch.val())
                cm.set('value', this.ui.ch.val())
                cm.save()
                this.updateFLChannels()
                this.ui.fc.val(1).trigger('change')
                this.ui.lc.val(this.ui.ch.val()).trigger('change')
            }
        },

        saveFirstChannel: function(e) {
            if (!this.settings) return
            var cm = this.settings.findWhere({ name: 'first_ch' })
            if (cm) {
                cm.set('value', this.ui.fc.val())
                cm.save()
            }
        },

        saveLastChannel: function(e) {
            if (!this.settings) return
            var cm = this.settings.findWhere({ name: 'last_ch' })
            if (cm) {
                cm.set('value', this.ui.lc.val())
                cm.save()
            }
        },


        saveElement: function(e) {
            if (!this.settings) return
            var cm = this.settings.findWhere({ name: 'element' })
            if (cm) {
                this.trigger('setting:update', 'element', this.ui.el.val())
                cm.set('value', this.ui.el.val())
                cm.save()
            }
        },


        updateFLChannels: function() {
            cc = this.settings.findWhere({ name: 'channels' })
            chs = ''
            _.each(_.range(cc.get('value')), function(c) {
                chs += '<option value="'+(c+1)+'">'+(c+1)+'</option>'
            })
            this.ui.fc.html(chs)
            this.ui.lc.html(chs)
        },


        updateSettings: function() {
            this.updateFLChannels()
            var types = {
                cards: this.ui.ca,
                channels: this.ui.ch,
                first_ch: this.ui.fc,
                last_ch: this.ui.lc,
                element: this.ui.el,
                bpkv: this.ui.bpkv,
            }

            this.settings.each(function(m) {
                var w = types[m.get('name')]
                if (w) {
                    w.val(m.get('value'))
                    this.trigger('setting:update', m.get('name'), m.get('value'))
                }

            }, this)
        },


        editCalibration: function(e) {
            e.preventDefault()

            var val = this.ui.cs.val()
            var cm = this.calibrations.findWhere({ type: val })
            if (cm) {
                app.dialog.show(new ModalView({ 
                    title: 'Edit Calibration: '+val, 
                    view: new CalibrationEditor({ model: cm }),
                    buttons: {
                      'Save': 'onSave',
                      'Cancel': 'closeDialog',
                    },

                    onSave: function(e) {
                        e.preventDefault()
                        cm.save({ raw: cm.get('raw') }, {
                            success: function() {
                                app.dialog.hideDialog()
                                app.status({ message: val + ' saved' })
                            }
                        })
                    },
                }))

            }
        },


        update: function(e) {
            e.preventDefault()
            // this.module.doFetch()
            this.pmodules.trigger('change')
        },

        findModule: function(options) {
            // var module = null
            var modules = []
            this.modules.each(function(m,i) {
                var name = m.get('module')
                // if (options.regexp.test(name)) module = m.get('module')
                if (options.regexp.test(name)) modules.push(m.get('module'))
            }, this)

            // return module
            return modules
        },

        showModule: function(options) {
            var mod = this.findModule({ regexp: options.regexp })
            this.ui.module.val(mod).trigger('change')
        },

        loadModule: function(e) {
            console.log('modules changed', e)
            var mods = _.map(this.ui.module.val(), function(v) { var m = new Module(); m.queryParams.module = v; return m })
            this.pmodules.reset(mods)
            // this.module.queryParams.module = this.ui.module.val()
            // var ready = this.module.doFetch()
        },


        disable: function(target) {
            this.ui.steps.find('li').addClass('disable')
            $(target).closest('li').removeClass('disable').addClass('active')
            $(target).closest('li').find('i').eq(0).addClass('fa-spin')
            this.trigger('disable')
        },

        reactivate: function() {
            console.log('reactivate')
            // this.calibrations.fetch()
            this.modules.fetch()
            this.ui.steps.find('li').removeClass('disable').removeClass('active')
            this.ui.steps.find('i').removeClass('fa-spin')
            this.trigger('reactivate')
        },


        saveSettings: function (e) {
            if (e) e.preventDefault()
            this.server.runScript({ script: 'save_settings', args: [this.ui.epics.is(':checked')?1:0] })
        },


        reset: function (e) {
            e.preventDefault()
            this.server.runScript({ script: 'reset' })
            var self = this
            setTimeout(function() {
                self.calibrations.fetch()
            }, 1000) 
        },

        dtc: function (e) {
            e.preventDefault()
            this.server.runScript({ script: 'dtc_from_trigger' })
        },


        gainOffset: function (e) {
            e.preventDefault()
            this.disable(e.target)
            this.server.runScript({ script: 'set_gain_offset' })
        },


        gainOffsetReport: function(e) {
            e.preventDefault()

            app.dialog.show(new ModalView({ 
                title: 'Gain Offset Summary',
                view: new GainOffsetSummary(),
            }))
        },


        triggerThreshold: function (e) {
            e.preventDefault()
            this.disable(e.target)
            this.server.runScript({ script: 'measure_trigger_threshold', args: [this.ui.evtol.val(), this.ui.evwidth.val(), this.ui.ign.is(':checked')?1:0] })
        },

        triggerThresholdPlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /hist_diff1_trig_b/ })
        },


        eventTiming: function (e) {
            if (e) {
                e.preventDefault()
                this.disable(e.target)
            }
            this.server.runScript({ script: 'measure_event_timing', args: [this.ui.minev.val(), this.ui.maxev.val()] })
        },

        eventTimingPlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /trig_b_ave_phase3_\d+/ })
        },


        eventShape: function (e) {
            if (e) {
                e.preventDefault()
                this.disable(e.target)
            }
            this.server.runScript({ script: 'measure_event_shape', args: [this.ui.el.val(), this.ui.minev.val(), this.ui.maxev.val()] })
        },

        eventShapePlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /ev_shape_ave_phase3_\d+/ })
        },


        eventCrossTalk: function (e) {
            if (e) {
                e.preventDefault()
                this.disable(e.target)
            }
            this.server.runScript({ script: 'measure_event_xtk', args: [this.ui.evtol.val(), this.ui.xtkminev.val(), this.ui.xtkmaxev.val()] })
        },

        eventCrossTalkPlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /event_xtk_phase\d+/ })
        },


        resetTail: function(e) {
            if (e) {
                e.preventDefault()
                this.disable(e.target)
            }
            this.server.runScript({ script: 'measure_reset_tail', args: [this.ui.sdelay.val(), this.ui.siterate.is(':checked')?1:0, this.ui.sthresh.val(), this.ui.sscale.val()] })
        },

        resetTailPlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /tail_ave_raw_ave/ })
        },

        resetHistPlot: function(e) {
            e.preventDefault()
            app.dialog.show(new ModalView({ 
                title: 'Resets Histogram', 
                view: new ResetHist(),
            }))
        },

        editReset: function(e) {
            e.preventDefault()
            var fs = this.settings.findWhere({ name: 'first_ch' })
            first = fs ? (fs.get('value')-1) : 0

            var chs = this.settings.findWhere({ name: 'channels' })
            channels = chs ? chs.get('value') : 1

            var crds = this.settings.findWhere({ name: 'cards' })
            var cards = crds ? crds.get('value') : 1

            app.dialog.show(new ModalView({ 
                title: 'Reset Detection',
                view: new ResetEditor({ server: this.server, channel: first, channels: channels, cards: cards }),
            }))
        },


        eventGain: function(e) {
            if (e) {
                e.preventDefault()
                this.disable(e.target)
            }
            this.server.runScript({ script: 'measure_gain', args: [this.ui.el.val(), this.ui.bpkv.val(), this.ui.pk.val(), this.ui.bstart.val(), this.ui.bstop.val()] })
            var s = this.settings.findWhere({ name: 'bpkv' })
            if (s) {
                s.set('value', parseInt(this.ui.bpkv.val()))
                this.trigger('setting:update', 'bpkv', parseInt(this.ui.bpkv.val()))
            }
        },

        eventGainPlot: function(e) {
            e.preventDefault()
            this.showModule({ regexp: /moo_\d+/ })
        },



        findFetchEventStats: function() {
            this.inmod.queryParams.module = this.findModule({ regexp: /num_ave_phase1_\d+/ })[0]
            this.outmod.queryParams.module = this.findModule({ regexp: /num_ave_phase2_\d+/ })[0]

            ready = []
            ready.push(this.inmod.doFetch())
            ready.push(this.outmod.doFetch())

            var promise = $.when.apply($, ready)
            promise.done(this.updateEventStats.bind(this))

            // refresh calibration commands
            this.calibrations.fetch()

            // this.showModule({ regexp: /trig_b_ave_phase3_\d+/ })
            return promise
        },

        calcRatio: function() {
            var fs = this.settings.findWhere({ name: 'first_ch' })
            var ch = fs ? (fs.get('value')-1) : 0
            return (this.inmod.get('data')[0][ch]/this.outmod.get('data')[0][ch]).toFixed(1)
        },

        updateEventStats: function(e) {
            var fs = this.settings.findWhere({ name: 'first_ch' })
            var ch = fs ? (fs.get('value')-1) : 0
            this.ui.inc.html(this.inmod.get('data')[0][ch])
            this.ui.oc.html(this.outmod.get('data')[0][ch])

            var ratio = this.calcRatio()

            this.ui.cr.html(ratio)
            if (ratio < 3) this.ui.cr.addClass('inactive')
              else this.ui.cr.removeClass('inactive')
        },


        evTimingError: function(l) {
            var chrex = /channel (\d+)/
            var mat = chrex.exec(l)
            var channels = this.settings.findWhere({ name: 'channels' })
            if (mat[1] < channels.get('value')) {
                this.noFluxError()
            }
        },

        fluxError: function() {
            this.trigger('error')
            app.popup({ title: 'Flux Detected', message: 'Please make sure there is no flux on the detector, if there is no flux there may be an issue with your detector' })
        },

        highFluxError: function() {
            this.trigger('error')
            app.popup({ title: 'High Flux Detected', message: 'The current incident flux on the detector is too high for this calibration step, please reduce' })
        },

        noFluxError: function() {
            this.trigger('error')
            app.popup({ title: 'No Flux Detected', message: 'There is currently no flux on the detector. This step requires 20-30kcps' })
        },

        noDetectorError: function(l) {
            console.log('no det', l)
            var chrex = /(\d+)/
            var mat = chrex.exec(l)
            var channels = this.settings.findWhere({ name: 'channels' })
            if (mat[1] < channels.get('value')) {
                this.trigger('error')
                app.popup({ title: 'No Detector', message: 'There doesnt seem to be a detector connected to channel '+mat[1] })
            }
        },

        checkFlux: function() {
            var promise = this.findFetchEventStats()
            var self = this
            promise.done(function() {
                var ratio = self.calcRatio()
                if (ratio > 6) self.highFluxError()
                if (isNaN(ratio)) self.noFluxError()
            })
            
        },

        gainError: function() {
            this.reactivate()
            this.trigger('error')
            app.popup({ title: 'No Detector', message: 'There doesnt seem to be a detector connected, or its output its outside the acceptable range of -4 - +4v' })
        },

        initialize: function(options) {
            this.server = options.server
            this.module = options.module
            this.pmodules = options.modules

            this.refreshGO = _.debounce(this.refreshGO.bind(this), 500)

            this.server.registerServerEvent({ regexp: /Triggers Saved/, event: 'triggers:saved' })
            this.listenTo(this.server, 'triggers:saved', this.findFetchEventStats, this)

            this.server.registerServerEvent({ regexp: /Reset Correction Saved/, event: 'tail:finished' })
            this.server.registerServerEvent({ regexp: /Gain Saved/, event: 'gain:finished' })

            this.server.registerServerEvent({ regexp: /Measure Event Shape Finished/, event: 'evshape:finished' })
            this.server.registerServerEvent({ regexp: /Measure Event Timing Finished/, event: 'evtiming:finished' })
            this.server.registerServerEvent({ regexp: /Range\/Offset Complete/, event: 'ro:finished' })
            this.server.registerServerEvent({ regexp: /Measure Event Xtk Finished/, event: 'evxtk:finished' })

            this.server.registerServerEvent({ regexp: /ERROR Channel \d+ found only/, event: 'threshold:error' })
            this.server.registerServerEvent({ regexp: /ERROR: Missing OTD signal on channel \d+/, event: 'evtiming:error' })

            this.server.registerServerEvent({ regexp: /WARNING : Cannot find event end point on channel \d+. Omitting/, event: 'evshape:error' })

            this.server.registerServerEvent({ regexp: /\d+\t0\t0\t0\t0\t0/, event: 'detector:error' })
            this.server.registerServerEvent({ regexp: /Range\/Offset Error/, event: 'gain:error' })

            // this.server.registerServerEvent({ regexp: /ERROR Channel \d+ found only/, event: 'timing:error' })

            this.listenTo(this.server, 'triggers:saved', this.reactivate, this)
            this.listenTo(this.server, 'tail:finished', this.reactivate, this)
            this.listenTo(this.server, 'gain:finished', this.reactivate, this)
            this.listenTo(this.server, 'evshape:finished', this.reactivate, this)
            this.listenTo(this.server, 'evxtk:finished', this.reactivate, this)
            // this.listenTo(this.server, 'ro:finished', this.reactivate, this)
            this.listenTo(this.server, 'ro:finished', this.refreshGO, this)

            this.listenTo(this.server, 'playback:saved', this.pbSaved, this)

            this.listenTo(this.server, 'detector:error', this.noDetectorError, this)
            this.listenTo(this.server, 'threshold:error', this.fluxError, this)

            this.listenTo(this.server, 'evshape:finished', this.checkFlux, this)
            this.listenTo(this.server, 'evshape:error', this.noFluxError, this)
            this.listenTo(this.server, 'evtiming:finished', this.checkFlux, this)
            this.listenTo(this.server, 'evtiming:error', this.evTimingError, this)
            this.listenTo(this.server, 'gain:error', this.gainError, this)
            

            this.inmod = new Module()
            this.outmod = new Module()

            // this.files = new PlaybackFiles()
            this._ready = []
            // this._ready.push(this.files.fetch())

            this.modules = new Modules()
            this.listenTo(this.modules, 'sync', this.updateModules)
            this._ready.push(this.modules.fetch())

            this.calibrations = new CalibrationCommands()
            this._ready.push(this.calibrations.fetch())

            this.settings = new Settings()
            this._sp = this.settings.fetch()
            this._ready.push(this._sp)

            this.wds = new WDs()
            console.log('wds', this.wds)
            this._ready.push(this.wds.fetch())

            this.gains = new Gains()
            this._ready.push(this.gains.fetch())

            this.pbview = new PlaybackView({ settings: this.settings, server: this.server })
        },

        settingsPromise: function() {
            return this._sp
        },


        onRender: function() {
            $.when.apply($, this._ready).done(this.doOnRender.bind(this))

            this.ui.ch.html(this.generateChannels())

            this.ui.ca.html('')
            var cards = [1,2,3,4,5,6,7,8]
            _.each(cards, function(c) {
                this.ui.ca.append('<option value="'+c+'">'+c+'</option>')
            }, this)

            this.ui.el.html(this.generateElements())

            this.ui.cs.trigger('change')
            this.pb.show(this.pbview)
        },

        generateChannels: function() {
            var channels = [1,2,4,5,6,7,8,10,16,20,30,32,40,60,64,80,100]
            var opts = ''
            _.each(channels, function(c) {
                opts += '<option value="'+c+'">'+c+'</option>'
            }, this)

            return opts
        },

        generateElements: function() {
            var str = ''
            var elements = {
                'Fe55': 'Fe55',
                'Fe (K)': 'Fe',
                'Pt (L)': 'Pt',
                'Mo (K)': 'Mo',
                'Br (K)': 'Br',
                'Cu (K)': 'Cu',
                'Au (L)': 'Au',
                'Zr (K)': 'Zr',
                'Pd (K)': 'Pd',
                'Sb (K)': 'Sb',
                'Se (K)': 'Se',
            }
            _.each(elements, function(e,n) {
                str += '<option value="'+e+'">'+n+'</option>'
            })

            return str
        },

        doOnRender: function() {
            // this.ui.file.html(this.files.opts())
            this.updateModules()
            this.findFetchEventStats()
            this.updateCalibSettings()
            this.updateSettings()
            this.updateWDs()
            this.bindRunAvg()
            this.bindEventXtkCorr()
            this.bindResetXtkCorr()

            if (app.generation.get('generation') == 2 || app.generation.get('generation') == 3) this.gos.show(new GOView({ settings: this.settings, calibrations: this.calibrations, gains: this.gains }))


            var xtkmap = this.calibrations.findWhere({ type: 'event-xtk-map' })
            if (xtkmap) {
                console.log('xtkmap', xtkmap, xtkmap.qualifiers())
                var opts = ''
                xtkmap.qualifiers().each(function(q) {
                    if (q.get('qualifier') == 'no-enables' || q.get('qualifier') == 'num-chan' || q.get('qualifier') == 'path') return
                    var sel = q.get('value') ? 'selected="selected"' : ''
                    opts += '<option value="'+q.get('qualifier')+'" '+sel+'>'+q.get('qualifier')+'</options>'
                })
                this.ui.xtkmap.html(opts)
            }
        },

        changeWD: function(e) {
            var sel = this.wds.findWhere({ name: this.ui.cwd.val() })
            if (sel) {
                sel.set('isSelected', true)
                sel.save({}, {
                    success: this.refresh.bind(this)
                })
            }
        },

        addWD: function(e) {
            e.preventDefault()
            var safe = this.ui.wdname.val().replace(/\W/g, '')

            var self = this
            var wd = new WD({ name: safe })
            wd.save({}, {
                type: 'POST',
                success: function() {
                    self.wds.add(wd)
                    self.updateWDs()
                    self.ui.wdname.val('')
                }
            })
        },

        refresh: function() {
            this._ready = []
            // this._ready.push(this.files.fetch())
            this._ready.push(this.modules.fetch())
            this._ready.push(this.calibrations.fetch())
            this._ready.push(this.settings.fetch())

            // :( TODO: trigger an event
            this.pbview.refreshPlaybacks()

            $.when.apply($, this._ready).done(this.doOnRender.bind(this))
        },

        refreshGO: function() {
            console.log('refreshGO')
            this.reactivate()
            this.calibrations.fetch()
        },

        updateWDs: function() {
            console.log(this.wds)
            this.ui.cwd.html(this.wds.opts())
            var cur = this.wds.findWhere({ isSelected: true })
            if (cur) this.ui.cwd.val(cur.get('name'))
        },

        updateCalibSettings: function() {
            this.ui.cs.html(this.calibrations.opts())
        },

        updateModules: function() {
            this.ui.module.html(this.modules.opts())
        },

    })

})