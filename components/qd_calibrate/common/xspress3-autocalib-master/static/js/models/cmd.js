define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'stream',
		url: '/server/send',
	})



})