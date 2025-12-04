define(['marionette',
		'views/form',
		'tpl!templates/calibeditor.html',
		'tpl!templates/param.html'
	], function(Marionette, FormView,
		template, paramtemplate) {


	var ParamView = Marionette.ItemView.extend({
		tagName: 'li',
		getTemplate:function() {
			if (this.getOption('base').get('count') > 0) return paramtemplate
			else return _.template('')
		},

		initialize: function() {
			this.listenTo(this.getOption('base'), 'changed:count', this.render)
		}
	})

	var ParamsView = Marionette.CollectionView.extend({
		childView: ParamView,
		tagName: 'ul',

		childViewOptions: function() {
			return {
				base: this.getOption('base')
			}
		}

	})
	

	return FormView.extend({
		storeOnValidate: true,
		storeNotSilent: true,
		template: template,

		regions: {
			form: '.form'
		},

		ui: {
			sel: 'select[name=selected]',
			desc: '.desc',
		},

		events: {
			'change @ui.sel': 'select',
			'click a.add': 'add',
			'click a.del': 'del',
		},

		add: function(e) {
			e.preventDefault()
			this.model.add()
			this.updateCount()
		},

		del: function(e) {
			e.preventDefault()
			this.model.removeCurrent()
			this.updateCount()
		},

		select: function(e) {
			this.model.set('selected', this.ui.sel.val())
			this.setValues()
		},

		createModel: function() {},

		onRender: function() {
			var pv = new ParamsView({ collection: this.model.qualifiers(), base: this.model })
			this.form.show(pv)

			this.updateCount()
			this.setValues()
			this.ui.desc.text(this.model.description)
		},

		updateCount: function() {
			var out = ''
			console.log(_.range(this.model.get('count')))
			_.each(_.range(this.model.get('count')), function(i) {
				out += '<option value="'+i+'">'+(i+1)+'</option>'
			})

			console.log('outs', out)
			this.ui.sel.html(out)
		},


		setValues: function() {
			console.log(this.model.attributes)
			this.$el.find('input[type="checkbox"]').prop('checked', false)
			_.each(this.model.attributes, function(v, k) {
                if (typeof(this.model.get(k)) == typeof(false)) {
                    if (this.model.get(k)) this.$el.find('input[name='+k+']').prop('checked', true)
                    else this.$el.find('input[name='+k+']').prop('checked', false)
                } else this.$el.find('[name='+k+']').val(this.model.get(k))
            }, this)
		},

	})


})