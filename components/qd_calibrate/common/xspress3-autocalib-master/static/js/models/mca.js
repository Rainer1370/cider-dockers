define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'channel',
		url: '/mca',
	})



})