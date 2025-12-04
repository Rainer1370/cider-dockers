define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'file',
		url: '/mca/list',

		defaults: {
			timestampiso: new Date()
		},

		initialize: function() {
			this.listenTo(this, 'change:timestamp change:mcas', this.setFields)
			this.attributes.mcas_col = new Backbone.Collection()
			this.setFields()
			this.listenTo(this.attributes.mcas_col, 'change:isSelected', this.triggerSubChange)
		},

		setFields: function() {
			this.attributes.mcas_col.reset(this.get('mcas') || [])
			this.set('timestampiso', new Date(this.get('timestamp')))
		},

		triggerSubChange: function(e) {
			this.trigger('mcas:changed', e)
		}

	})



})