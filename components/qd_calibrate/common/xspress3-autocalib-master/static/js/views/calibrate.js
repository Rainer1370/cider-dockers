define(['marionette',
	'utils',
	'tpl!templates/calibrate.html'], function(Marionette,
		utils,
		template) {
	

	var CalibrateStep = Marionette.ItemView.extend({
		template: _.template('<h1><%=title%></h1><p class="message"><%=message%></p><progress min="0" max="100" value="0"></progress><p class="ready"></p><div class="buttons"><a href="#" class="button back"><i class="fa fa-arrow-left"></i> Back</a> <a href="#" class="button run"><i class="fa fa-cog"></i> Run</a> <a href="#" class="button next"><i class="fa fa-arrow-right"></i> Next</a></div>'),

		ui: {
			run: '.run',
			save: '.save',
			next: '.next',
			back: '.back',
			rdy: '.ready',
			prog: 'progress',
		},

		events: {
			'click @ui.next': 'triggerNext',
			'click @ui.back': 'triggerBack',
			'click @ui.run': 'run',
		},

		autoTrigger: false,

		increment: function(amount) {
			if (!this.autoTrigger) return
			this.ui.prog.val(this.ui.prog.val()+amount)
		},

		initialize: function(options) {
			this.calibconfig = options.calibconfig
			this.mcaview = options.mcaview

			this.listenTo(this.calibconfig, 'reactivate', this.finished, this)
			this.listenTo(this.calibconfig, 'error', this.error, this)
			this.listenTo(this.calibconfig, 'playback:saved', this.pbSaved, this)

			this.step = this.model.collection.indexOf(this.model)
		},	

		onRender: function() {
			this.ui.next.hide()
			if (this.step == 0) this.ui.back.hide()
		},

		save: function() {
			this.ui.run.find('i').addClass('fa-spin')
			this.calibconfig.savePlayback()
		},

		pbSaved: function() {
			this.ui.run.find('i').removeClass('fa-spin')
			this.ui.rdy.append('<br />Scope Mode Data Saved')
			this.ui.next.show()
			this.ui.prog.val(100)
		},

		run: function(e) {
			var fn = this.model.get('script')

			this.autoTrigger = true
			this.ui.run.find('i').addClass('fa-spin')
			this.calibconfig[fn](e)
		},

		error: function() {
			this.ui.next.addClass('dim')
		},

		finished: function(e) {
			if (this.autoTrigger) {
				this.autoTrigger = false
				this.ui.run.find('span').html('Re-run')

				this.ui.rdy.html('Calibration Step Completed')
				this.calibconfig.saveSettings()
				this.ui.prog.val(60)

				var self = this
				setTimeout(function() {
					self.ui.run.find('i').removeClass('fa-spin')
					self.ui.rdy.append('<br />Settings Saved')
					self.ui.prog.val(70)
					if ((self.step == 1 && (app.generation.get('generation') == 2 || app.generation.get('generation') == 3)) || (self.step == 0 && app.generation.get('generation') != 2)) {
						self.ui.run.find('i').addClass('fa-spin')
						self.save()
						self.ui.prog.val(80)
					} else {
						self.ui.next.show()
						self.ui.prog.val(100)
					}
				}, 2000)
			}
		},

		triggerNext: function() {
			var step = this.model.collection.indexOf(this.model)
			var next = this.model.collection.at(step+1)
			if (next) next.set({ isSelected: true })
			// this.trigger('next')
		},

		triggerBack: function() {
			var step = this.model.collection.indexOf(this.model)
			var prev = this.model.collection.at(step-1)
			if (prev) prev.set({ isSelected: true })
			// this.trigger('back')
		},
	})


	var CalibGroup = CalibrateStep.extend({
		run: function(e) {
			this.autoTrigger = true
			this.subStep = 0
			this.ui.run.find('i').addClass('fa-spin')
			this.ui.rdy.append('<br />Measuring Event Timing')
			this.calibconfig.eventTiming()
		},

		pbSaved: function(e) {
			if (this.autoTrigger == true) {
				this.ui.rdy.append('<br />Measuring Event Shape')
				this.calibconfig.eventShape()
				this.ui.prog.val(40)
			}
		},

		finished: function(e) {
			if (this.autoTrigger == true) {
				if (this.getOption('mr').is(':checked') && this.subStep == 1) this.subStep++

				if (this.subStep == 0) {
					this.ui.rdy.append('<br />Saving Scope Mode Data')
					this.ui.prog.val(20)
					this.save()
				} else if (this.subStep == 1) {
					this.ui.rdy.append('<br />Measuring Reset Shape (may take a while...)')
					this.calibconfig.resetTail()
					this.ui.prog.val(60)
				} else if (this.subStep == 2) {
					this.ui.rdy.append('<br />Measuring Event Gain')
					this.calibconfig.eventGain()
					this.ui.prog.val(80)
				} else {
					this.ui.rdy.html('Calibration Step Completed')
					this.ui.rdy.append('<br />Saving Settings')
					this.ui.prog.val(90)

					this.calibconfig.saveSettings()

					var self = this
					setTimeout(function() {
						self.ui.run.find('i').removeClass('fa-spin')
						self.ui.run.find('span').html('Re-run')
						self.ui.next.show()
						self.ui.rdy.append('<br />Collecting MCA')
						self.mcaview.csw()
						self.ui.prog.val(100)
					}, 2000)
					this.autoTrigger = false
				}

				this.subStep++
			}
		},
	})


	var FinishedCalib = CalibrateStep.extend({
		onRender: function() {
			this.ui.next.hide()
			this.ui.run.hide()
			this.ui.prog.hide()
		}
	})



	var StepsCollection = Backbone.Collection.extend({
		initialize: function() {
			this.on('change:isSelected', this.onSelectedChanged, this);
		},

		onSelectedChanged: function(model) {
			this.each(function(model) {
		  		if (model.get('isSelected') === true && !model._changing) {
		      		model.set({isSelected: false})
		  		}
			})
			this.trigger('selected:change')
		}
	})


	var StepNavView = Marionette.ItemView.extend({
		tagName: 'li',
		template: _.template('<%=title%>'),

		events: {
			'click': 'select',
		},

		modelEvents: {
			'change:isSelected': 'setSelected'
		},

		onRender: function() {
			this.setSelected()
			this.setActive()
		},

		select: function(e) {
			e.preventDefault()
			this.model.set({ isSelected: true })
		},

		setSelected: function() {
			this.model.get('isSelected') ? this.$el.addClass('selected') : this.$el.removeClass('selected')
		},

		setActive: function() {
			this.model.get('isActive') ? this.$el.addClass('active') : this.$el.removeClass('active')
		},
	})

	var StepsNavView = Marionette.CollectionView.extend({
		tagName: 'ol',
		className: 'rounded',
		childView: StepNavView,
	})


	return Marionette.LayoutView.extend({
		template: template,
		// className: 'auto-calib',


		ui: {
			reset: '.reset',
			el: 'select[name=element]',
			ch: 'select[name=channels]',
			mr: 'input[name=mr]',
		},

		events: {
			'click @ui.reset': 'reset',
			'change @ui.ch': 'updateChannel',
			'change @ui.el': 'updateElement',
		},

		regions: {
			nav: '.nav',
			step: '.steps',
		},

		updateElement: function(e) {
			this.calibconfig.ui.el.val(this.ui.el.val()).trigger('change')
		},

		updateChannel: function(e) {
			this.calibconfig.ui.ch.val(this.ui.ch.val()).trigger('change')
		},

		increment: function(e, l) {
			amount = e == 'md:increment' ? 2 : 1
			amount = e == 'rt:increment' ? 0.5 : amount
 			this.step.currentView.increment(amount)
		},

		initialize: function(options) {
			this.server = options.server

			this.server.registerServerEvent({ regexp: /refined start of good/, event: 'rt:increment' })
			this.server.registerServerEvent({ regexp: /Thread index 0 finished/, event: 'mes:increment' })
			this.server.registerServerEvent({ regexp: /From scanning resets/, event: 'mt:increment' })
			this.server.registerServerEvent({ regexp: /xspress3 adc-board set-gain/, event: 'md:increment' })
			this.server.registerServerEvent({ regexp: /xspress3 adc-board set-offset/, event: 'md:increment' })
            this.listenTo(this.server, 'rt:increment', this.increment)
            this.listenTo(this.server, 'mes:increment', this.increment)
            this.listenTo(this.server, 'mt:increment', this.increment)
            this.listenTo(this.server, 'md:increment', this.increment)

			this.calibconfig = options.calibconfig.rconfig.currentView
			this.mcaview = options.mcaview
			this.listenTo(this.calibconfig, 'setting:update', this.updateSettings, this)

			var steps = [
				{ view: CalibrateStep, title: 'Measure Background', script: 'triggerThreshold', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and that it is not being exposed to beam' },
				{ view: CalibGroup, title: 'Measure Events', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and is exposed to around 20-30kcps' },
				// { view: CalibrateStep, title: 'Measure Event 1', script: 'eventTiming', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and is exposed to around 20-30kcps' },
				// { view: CalibrateStep, title: 'Measure Event 2', script: 'eventShape', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and is exposed to around 20-30kcps' },
				// { view: CalibrateStep, title: 'Measure Reset', script: 'resetTail', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and is exposed to around 20-30kcps' },
				// { view: CalibrateStep, title: 'Calibrate Energy', script: 'eventGain', message: 'No beam is nessesary for this step' },
				{ view: FinishedCalib, title: 'Calibration Complete', message: 'The Xspress 3 system has been successfully calibrated, please collect an MCA from the &quot;MCA Tab&quot; to check performance' },
			]

			if (app.generation.get('generation') == 2 || app.generation.get('generation') == 3) steps.unshift(
				{ view: CalibrateStep, title: 'Match Detector', script: 'gainOffset', message: '<i class="fa fa-exclamation"></i>Please make sure the detector is connected and that it is being exposed to high flux' }
			)

			this.steps = new StepsCollection(steps)
			this.listenTo(this.steps, 'change:isSelected', this.goto, this)
			this.lastStep = null
		},

		updateSettings: function(property, value) {
			console.log('setting', property, value)
			if (property == 'element') this.ui.el.val(value)
			if (property == 'channels') this.ui.ch.val(value)
		},

		doSelect: function() {
			this.lastStep = this.calibconfig.settings.findWhere({ name: 'laststep' })
			console.log('laststep val', this.lastStep.get('value'))
			if (this.lastStep.get('value')) this.steps.at(this.lastStep.get('value')).set({ isSelected: true })
			else this.steps.at(0).set({ isSelected: true })
		},

		onRender: function() {
			var p = this.calibconfig.settingsPromise()
			p.done(this.doSelect.bind(this))
			this.ui.el.html(this.calibconfig.generateElements())
			this.ui.ch.html(this.calibconfig.generateChannels())

			var clone = this.steps.clone()
			clone.pop()
			this.nav.show(new StepsNavView({ collection: clone }))
		},

		renderStep: function() {			
			var mod = this.steps.findWhere({ isSelected: true })

			var idx = this.steps.indexOf(mod)
			this.lastStep.set({ value: idx })
			this.lastStep.save()

			var view = mod.get('view')
			var step = new view({ calibconfig: this.calibconfig, mcaview: this.mcaview, model: mod, mr: this.ui.mr })
			// console.log('render step', step, this._step)
			this.step.show(step)
		},

		reset: function(e) {
			e.preventDefault()

			utils.confirm({
				title: 'Reset Calibration',
				content: 'Are you sure you want to reset the calibration? This cannot be undone',
				callback: this.doReset.bind(this, e)
			})
		},

		doReset: function(e) {
			this.calibconfig.reset(e)
			this.steps.at(0).set({ isSelected: true })
			this.ui.el.val('Fe55')
			this.renderStep()
		},


		goto: function(m) {
			var num = this.steps.indexOf(m)
			this._step = num
			this.renderStep()
		}

	})


})