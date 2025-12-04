define(['marionette',
	'collections/playbacks',
	'tpl!templates/playback.html'], function(Marionette, 
		Playbacks,
		template) {
	

	var ChannelModel = Backbone.Model.extend({
		idAttribute: 'channel',
		defaults: {
			stream: 0
		}
	})

	var ChannelCollection = Backbone.Collection.extend({
		model: ChannelModel
	})


	var ChannelItemView = Marionette.ItemView.extend({
		tagName: 'span',
		template: _.template('<%=channel+1%>: <select name="stream"></select> '),

		ui: {
			stream: 'select[name=stream]',
		},

		events: {
			'change @ui.stream': 'updateStream',
		},

		onRender: function() {
			_.each(_.range(2), function(i) {
				this.ui.stream.append('<option value="'+i+'">Pb'+i+'</option>')
			}, this)
			this.ui.stream.val(this.model.get('stream'))
		},

		updateStream: function() {
			this.model.set('stream', this.ui.stream.val())
		},
	})


	var ChannelCollectionView = Marionette.CollectionView.extend({
		childView: ChannelItemView
	})


	return Marionette.LayoutView.extend({
		template: template,

		ui: {
			file: 'select[name=file]',
			s1: 'select[name=stream1]',
			s2: 'select[name=stream2]',
			lp: 'a.load',
			sp: 'a.save',
		},

		events: {
			'change @ui.file': 'selectFile',
			'click a.load': 'loadPlayback',
			'click a.unload': 'unloadPlayback',
			'click a.save': 'savePlayback',
			'click a.dl': 'download',
			'click a.dla': 'downloadall',
			'click a.cm': 'compress',
		},

		regions: {
			chs: '.chs',
		},

		download: function(e) {
			e.preventDefault()
			window.location.href = app.apiurl+'/server/playback/download?file='+this.ui.file.val()
		},

		downloadall: function(e) {
			e.preventDefault()
			window.location.href = app.apiurl+'/server/playback/download_all'
		},

		compress: function(e) {
			e.preventDefault()
			Backbone.ajax({
				url: app.apiurl+'/server/playback/compress',
			})
		},

		loadPlayback: function(e) {
            e.preventDefault()
            this.server.runScript({ script: 'playback', args: [this.ui.file.val(), this.ui.s1.val(), this.ui.s2.val(), this.channelcol.toJSON()] })
            this.ui.lp.find('i').removeClass('fa-folder-open-o').addClass('fa-cog').addClass('fa-spin')
        },

        unloadPlayback: function(e) {
            e.preventDefault()
            this.server.runScript({ script: 'config' })
        },

        playbackLoaded: function() {
        	this.ui.lp.find('i').addClass('fa-folder-open-o').removeClass('fa-cog').removeClass('fa-spin')
        	app.status({ message: 'Playback Data Loaded'})
		},

        savePlayback: function(e) {
            if (e) e.preventDefault()
            this.server.runScript({ script: 'save_playback' })
        	this.ui.sp.find('i').removeClass('fa-save').addClass('fa-cog').addClass('fa-spin')
        },

        playbackSaved: function() {
        	this.refreshPlaybacks()
        	this.ui.sp.find('i').addClass('fa-save').removeClass('fa-cog').removeClass('fa-spin')
        	app.status({ message: 'Playback Data Saved'})
        },

		selectFile: function(e) {
			var f = this.playbacks.findWhere({ file: this.ui.file.val() })
			if (f) {
				var sc = f.get('streams')
				var opts = []
				_.each(_.range(sc), function(i) {
					opts += '<option value="'+i+'">'+(i+1)+'</option>'
				}, this)

				this.ui.s1.html(opts)
				this.ui.s2.html(opts)

			}
		},

		initialize: function(options) {
			this.server = options.server

			this.settings = options.settings
			this.listenTo(this.settings, 'sync', this.findChannels, this)

			this._ready = []
			this.playbacks = new Playbacks()
			this.listenTo(this.playbacks, 'sync', this.updateFiles, this)
			this._ready.push(this.playbacks.fetch())

			this.server.registerServerEvent({ regexp: /Playback Data Saved/, event: 'playback:saved' })
			this.server.registerServerEvent({ regexp: /xsp3_playback_load_x3/, event: 'playback:loaded' })
			this.listenTo(this.server, 'playback:saved', this.playbackSaved, this)
			this.listenTo(this.server, 'playback:loaded', this.playbackLoaded, this)

			this.channelcol = new ChannelCollection()
		},

		refreshPlaybacks: function() {
			this.playbacks.fetch()
		},

		findChannels: function() {
			this.channels = this.settings.findWhere({ name: 'channels' })
			if (this.channels) this.listenTo(this.channels, 'change:value', this.updateChannels, this)
		},

		updateChannels: function() {
			chs = []
			_.each(_.range(this.channels.get('value')), function(i) {
				chs.push({ channel: i })
			})

			this.channelcol.reset(chs)
		},

		onRender: function() {
			$.when.apply($, this._ready).done(this.doOnRender.bind(this))
			this.chs.show(new ChannelCollectionView({ collection: this.channelcol }))

			if (this.getOption('hideDL')) {
				this.$el.find('a.dl').hide()
				this.$el.find('a.dla').hide()
			}
			if (this.getOption('hideChannelConfig')) this.$el.find('.chc').hide()
			if (this.getOption('hideStreams')) this.$el.find('.streams').hide()
			if (this.getOption('hideHeader')) this.$el.find('h1').hide()

		},

		doOnRender: function() {
			this.findChannels()
			this.updateFiles()
			this.updateChannels()
		},

		updateFiles: function() {
			this.ui.file.html(this.playbacks.opts())
			this.selectFile()
		},

	})

})