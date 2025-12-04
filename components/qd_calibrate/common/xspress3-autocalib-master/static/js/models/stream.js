define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'stream',
		url: '/scope/stream',
	})



})