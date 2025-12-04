define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'type',
		urlRoot: '/server/calibration',

		// Help Strings for UI
		// { qual: 'string' }
		_help: {},

		// Required Qualifiers
		// [ ['path', { validation obj }], ... ]
		_rquals: [],

		// Optional Qualifiers
		// { qual: <has value { validation object } : 0 > }
		_equals: {},


		initialize: function(attrs, options) {
			// console.log('init', this.get('raw'))
			this.set({ selected: 0 }, { silent: true })
			// this.updateRaw()
			this.generate()

			this.on('change', this.updateRaw, this)
			this.on('change:selected', this.generate, this)
		},

		help: function(options) {
			var h = _.result(this, '_help')
			if (options.key in h) return h[options.key]
		},

		add: function(string) {
			console.log('add', this.get('raw'))
			if (!this.get('raw')) this.updateRaw()
			else {
				var lines = this.get('raw').replace(/\n$/, '').split('\n')
				this.set({ raw: lines.join('\n')+'\n'+lines[0] }, { silent: true })
			}

			this.generate()
			this.trigger('changed:count')
		},

		removeCurrent: function() {
			var lines = this.get('raw').replace(/\n$/, '').split('\n')
			var newraw = []
			_.each(lines, function(l, i) {
				if (i == this.get('selected')) return
				newraw.push(l)
			}, this)
			this.set({ raw: newraw.join('\n') }, { silent: true })
			this.generate()
		},


		qualifiers: function(options) {
			quals = []
			_.each(_.result(this, '_help'), function(h,q) {
				var qual = { qualifier: q, help: h, hasValue: false, required: false }

				_.each(_.result(this, '_rquals'), function(rq, i) {
					if (rq[0] == q) {
						qual.required = true
						qual.value = this.get(q)
						return
					}
				}, this)

				if (q in _.result(this, '_equals')) {
					qual.value = this.get(q) ? true : false
					if (_.result(this, '_equals')[q]) {
						qual.hasValue = true
						qual.valueValue = this.get(q+'-value')
					}
				}
				quals.push(qual)
			}, this)

			return new Backbone.Collection(quals)
		},


		generate: function() {
			var validation = {}
			if (!this.get('raw')) return
			// console.log('raw', this.get('raw'))

			// reset the model
			var raw = this.get('raw')
			var selected = this.get('selected')
			var type = this.get('type')
			this.clear({ silent: true })
			this.set({ raw: raw, selected: selected, type: type }, { silent: true })

			var lines = this.get('raw').replace(/\n$/, '').split('\n')
			this.set({ count: lines.length }, { silent: true })
			// console.log('cc', lines)
			if (this.get('selected') >= lines.length) return
			var s = lines[this.get('selected')].split(' ')
			// console.log('line', s)

			// console.log('s', s)

			// Remove <x3> <cmd>
			s = s.slice(_.result(this, '_command').split(' ').length)
			console.log('generating', type, s)
			_.each(_.result(this, '_rquals'), function(q,i) {
				this.set(q[0], s.shift())
				validation[q[0]] = q[1]
				validation[q[0]].required = true
			}, this)

			_.each(_.result(this, '_equals'), function(v, q) {
				if (v) { 
					validation[q+'-value'] = v
					validation[q+'-value'].required = false
				}
			})

			// console.log('valudatio', validation)
			this.__proto__.validation = validation

			next = null
			_.each(s, function(p,i) {
				if (next) {
					this.set(next+'-value', p)
					next = null
					return
				}

				_.each(_.result(this, '_equals'), function(ac, q) {
					if (q == p) {
						this.set(q, true)

						if (ac) {
							next = q
							return
						}
					}
				}, this)
			}, this)
		},


		updateRaw: function(options) {
			var s = [_.result(this, '_command')]
			var clone = _.clone(this.attributes)
			var rqs = _.result(this, '_rquals')
			_.each(rqs, function(q, i) {
				s.push(clone[q[0]])
				delete clone[q[0]]
			})

			var eqs = _.result(this, '_equals')
			_.each(clone, function(v, a) {
				if (a.endsWith('-value') || a == 'raw' || a == 'type' || a == 'count' || a == 'selected') return

				if (v) {
					s.push(a)
					if (eqs[a]) s.push(clone[a+'-value'])
				}
			})

			var lines = this.get('raw').split('\n')
			lines[this.get('selected')] = s.join(' ')

			// this.set({ raw: s.join(' ') }, { silent: true })
			this.set({ raw: lines.join('\n') }, { silent: true })
		},

	})


})