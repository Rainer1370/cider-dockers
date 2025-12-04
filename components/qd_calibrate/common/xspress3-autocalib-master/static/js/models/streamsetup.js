define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		url: '/scope/setup',

		defaults: {
			path: 0,
			card: 0,
			channel: 0,
			type: 'inp',
		},

		validation: {
			stream: {
				required: true,
				pattern: 'number',
			},

			path: {
				required: true,
				pattern: 'number',
			},

			card: {
				required: true,
				pattern: 'number',
			},

			channel: {
				required: true,
				pattern: 'number',
			},

			type: {
				required: true,
				pattern: 'word',
			},
		}
	})



})