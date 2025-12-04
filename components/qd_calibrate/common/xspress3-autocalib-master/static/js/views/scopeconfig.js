define(['marionette',
    'models/streamsetup',
    'collections/streamsetups',

    'collections/streamtypes',
    'collections/streamconfigs',

    'tpl!templates/scopeconfig.html',
	], function(Marionette, 
        StreamSetup, StreamSetups, StreamTypes, StreamConfigs,
        template) {

    var chan = _.map(_.range(100), function(i) { return '<option value="'+i+'">'+i+'</option>' }).join('\n')

    var StreamConfigView = Marionette.ItemView.extend({
        tagName: 'li',
        template: _.template('<%=stream+1%>: Channel: <select name="channel"></select> <select name="type"></select>'),

        modelEvents: {
            change: 'render',
        },

        ui: {
            chan: 'select[name=channel]',
            type: 'select[name=type]',
        },

        events: {
            'change @ui.chan': 'updateParam',
            'change @ui.type': 'updateParam',
        },

        updateParam: function(e) {
            var attr = $(e.target).attr('name')
            var val = $(e.target).val()

            this.model.set(attr, val)
            this.model.save()
        },

        onRender: function() {
            this.ui.chan.html(chan).val(this.model.get('channel'))

            var types = this.getOption('streamtypes').findWhere({ stream: this.model.get('stream') })
            this.ui.type.html(types.opts()).val(this.model.get('type'))
        }

    })


    var StreamConfigsView = Marionette.CollectionView.extend({
        tagName: 'ul',
        className: 'files',
        childView: StreamConfigView,
        childViewOptions: function() {
            return {
                streamtypes: this.getOption('streamtypes')
            }
        }
    })


	return Marionette.LayoutView.extend({
        className: 'scopeconfig',
		template: template,

        ui: {
            rscope: 'a.scope',
            config: 'select[name=config]',
            ch: 'select[name=channel]',
            str: 'select[name=streams]',
        },

        regions: {
            rstreams: '.streams'
        },


        events: {
            'click a.update': 'updateStreams',
            'click @ui.rscope': 'scope',
            'click a.save': 'saveScopeSettings',
            'change @ui.config': 'setConfig',
            'change @ui.ch': 'updateChannel',
            'change @ui.str': 'setNoStreams',
        },


        updateChannel: function() {
            this.streamsetups.each(function(setup) {
                setup.set('channel', this.ui.ch.val())
                setup.save()
            }, this)
        },

        saveScopeSettings: function(e) {
            if (e) e.preventDefault()

            this.streamsetups.each(function(setup) {
                setup.save()
            })
        },

        updateStreams: function(e) {
            if (e && e.preventDefault) e.preventDefault()
            this.streams.fetch().done(this.removeSpin.bind(this))
        },

        removeSpin: function() {
            this.ui.rscope.find('i').removeClass('fa-spin')
            if (this._starttime) {
                var took = ((new Date).getTime() - this._starttime)/1000
                // console.log('took', took)
                setTimeout(function() {
                    app.status({ message: 'Scope mode finished, took '+took+'s' })
                }, 3000)
            }
            this._starttime = null
        },

        scope: function(e) {
            e.preventDefault()
            this.ui.rscope.find('i').addClass('fa-spin')
            this._starttime = (new Date).getTime()
            this.server.scope()

        },


        initialize: function(options) {
            this.streams = options.streams

            this.server = options.server
            this.listenTo(this.server, 'scope:update', this.updateStreams, this)

            this._ready = []

            this.streamtypes = new StreamTypes()
            this._ready.push(this.streamtypes.fetch())

            this.streamconfigs = new StreamConfigs()
            this._ready.push(this.streamconfigs.fetch())

            this.streamsetups = new StreamSetups()

            this.listenTo(app.generation, 'sync', this.updateNoStreams, this)
        },

        setNoStreams: function(e, cb) {
            var self = this
            Backbone.ajax({
                url: '/api/scope/setstreams',
                data: {
                    streams: this.ui.str.val()
                },
                success: function() {
                    app.generation.set('scope_streams', parseInt(self.ui.str.val()))
                    self.setupStreams()
                    if (cb) cb.call(self)
                },
            })
        },

        updateNoStreams: function() {
            var gen = app.generation.get('generation')
            var scope_streams = {
                0: [6],
                2: [1,2,3,4,6],
                3: [4,8,16],
            }

            this.ui.str.empty()
            _.each(scope_streams[gen], function(v) {
                this.ui.str.append('<option value="'+v+'">'+v+'</option>')
            }, this)
            this.ui.str.val(app.generation.get('scope_streams'))
        },

        setupStreams: function(options) {
            var setups = []            
            var gen = app.generation.get('generation')
            var streams = app.generation.get('scope_streams')

            if (streams < 6 && streams > 1 && gen == 2) streams -= 1
            if (streams == 4 && gen == 3) streams -= 1
            if (streams == 8 && gen == 3) streams -= 2

            _.each(_.range(streams), function(i) {
                setups.push(new StreamSetup({ stream: i }))
            })

            if (gen == 2 && streams < 6) setups.push(new StreamSetup({ stream: 5 }))

            if (gen == 3 && (streams == 3 || streams == 6)) setups.push(new StreamSetup({ stream: 12 }))
            if (gen == 3 && streams == 6) setups.push(new StreamSetup({ stream: 13 }))
                
            this.streamsetups.reset(setups)
        },

        setConfig: function() {
            var c = this.streamconfigs.findWhere({ config: this.ui.config.val() })
            if (c) {
                var s = c.get('settings')
                this.ui.str.val(Object.keys(s).length)

                var self = this
                this.setNoStreams(null, function() {
                    _.each(s, function(settings, stream) {
                        var s = self.streamsetups.findWhere({ stream: parseInt(stream) })
                        if (s) s.set({ channel: settings[1], type: settings[2]})
                    }, self)

                    self.saveScopeSettings()
                })
                // this.scope()
            }
        },

        updateConfigs: function() {
            this.ui.config.html(this.streamconfigs.opts())
        },

        receiveEvent: function(e) {
            console.log('server event', e)
        },


        onRender: function() {
            $.when.apply($, this._ready).done(this.doOnRender.bind(this))
        },

        doOnRender: function() {
            this.setupStreams()
            this.rstreams.show(new StreamConfigsView({ collection: this.streamsetups, streamtypes: this.streamtypes }))
            this.ui.ch.html(chan)
            this.updateConfigs()
            this.updateNoStreams()

            this.ui.config.trigger('change')
        },




	})



})